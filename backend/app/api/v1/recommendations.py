from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.security import verify_admin_token
from app.db.models import LessonInstance, LessonStatus, ChangeLog
from app.schemas.recommendation import RecommendationRequest, ApplyRecommendationsRequest
from app.services.recommender import recommend_assignments
from app.services.lessons import apply_assignment
from app.services.changelog import log_change, get_changelog, revert_change

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

_idempotency_cache: dict[str, dict] = {}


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
    global _idempotency_cache

    if idempotency_key and idempotency_key in _idempotency_cache:
        return _idempotency_cache[idempotency_key]

    applied = []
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
            await db.rollback()
            return {"error": {"code": "apply_failed", "message": f"Failed to apply assignment for lesson {assignment.lesson_id}"}, "applied": applied}
        applied.append({"lesson_id": assignment.lesson_id, "success": True})

    await db.commit()

    result = {"applied": applied}
    if idempotency_key:
        _idempotency_cache[idempotency_key] = result

    return result
