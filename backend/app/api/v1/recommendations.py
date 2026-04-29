from fastapi import APIRouter, Depends, Header
from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_db
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import LessonInstance
from app.schemas.recommendation import RecommendationRequest, ApplyRecommendationsRequest
from app.services.recommender import recommend_assignments
from app.services.lessons import apply_assignment
from app.services.idempotency import get_record, save_record

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


def _slot_lock_key(slot_date, pair_number: int, classroom_id: int) -> int:
    # Deterministic 63-bit key for advisory transaction locks.
    return (slot_date.toordinal() * 1000 + pair_number * 100 + classroom_id) & 0x7FFFFFFFFFFFFFFF


@router.post("")
async def get_recommendations(
    data: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    recommendations = await recommend_assignments(db, data.lesson_ids)

    for rec in recommendations:
        if rec.assignment_type == "none":
            from app.services.split import try_split
            from app.services.swap import try_swap
            from app.services.candidates import get_lesson_type, get_required_capacity, get_original_classroom

            li_stmt = select(LessonInstance).where(LessonInstance.id == rec.lesson_id)
            li_result = await db.execute(li_stmt)
            li = li_result.scalar_one_or_none()
            if li:
                lt = await get_lesson_type(db, li)
                rc = await get_required_capacity(db, li)
                orig = await get_original_classroom(db, li)

                split_result = await try_split(db, li, lt, rc, orig)
                if split_result:
                    rec.assignment_type = split_result["assignment_type"]
                    rec.suggested_classroom_id = split_result["suggested_classroom_id"]
                    rec.secondary_classroom_id = split_result.get("secondary_classroom_id")
                    rec.total_cost = split_result["total_cost"]
                    continue

                swap_result = await try_swap(db, li, lt, rc, orig)
                if swap_result:
                    rec.assignment_type = swap_result["assignment_type"]
                    rec.suggested_classroom_id = swap_result["suggested_classroom_id"]
                    rec.swap_with_lesson_id = swap_result.get("swap_with_lesson_id")
                    rec.total_cost = swap_result["total_cost"]

    return {"recommendations": recommendations}


@router.post("/apply")
async def apply_recommendations(
    data: ApplyRecommendationsRequest,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    endpoint_name = "POST:/api/v1/recommendations/apply"
    final_idempotency_key = idempotency_key or data.idempotency_key

    if final_idempotency_key:
        existing = await get_record(db, final_idempotency_key, endpoint_name)
        if existing:
            return existing.response_payload

    applied = []
    async with db.begin():
        await db.execute(text("SET LOCAL TRANSACTION ISOLATION LEVEL SERIALIZABLE"))

        lesson_ids = [a.lesson_id for a in data.assignments]
        li_stmt = select(LessonInstance).where(LessonInstance.id.in_(lesson_ids))
        li_result = await db.execute(li_stmt)
        lesson_map = {li.id: li for li in li_result.scalars().all()}

        lock_keys: set[int] = set()
        for assignment in data.assignments:
            lesson = lesson_map.get(assignment.lesson_id)
            if not lesson:
                raise api_error(404, "lesson_not_found", f"Lesson {assignment.lesson_id} not found")

            target_classrooms = [
                assignment.classroom_id,
                assignment.secondary_classroom_id,
                assignment.swap_target_classroom_id,
            ]
            for classroom_id in target_classrooms:
                if classroom_id is None:
                    continue
                lock_keys.add(_slot_lock_key(lesson.date, lesson.pair_number, classroom_id))

        for key in sorted(lock_keys):
            await db.execute(select(func.pg_advisory_xact_lock(key)))

        for assignment in data.assignments:
            assignment_dict = {
                "lesson_id": assignment.lesson_id,
                "classroom_id": assignment.classroom_id,
                "secondary_classroom_id": assignment.secondary_classroom_id,
                "assignment_type": assignment.assignment_type,
                "swap_with_lesson_id": assignment.swap_with_lesson_id,
                "swap_target_classroom_id": assignment.swap_target_classroom_id,
            }
            success = await apply_assignment(db, assignment_dict)
            if not success:
                raise api_error(
                    409,
                    "apply_failed",
                    f"Failed to apply assignment for lesson {assignment.lesson_id}",
                )
            applied.append({"lesson_id": assignment.lesson_id, "success": True})

    result = {"applied": applied}
    if final_idempotency_key:
        try:
            async with db.begin():
                await save_record(db, final_idempotency_key, endpoint_name, result, 200)
        except IntegrityError:
            await db.rollback()
            existing = await get_record(db, final_idempotency_key, endpoint_name)
            if existing:
                return existing.response_payload

    return result
