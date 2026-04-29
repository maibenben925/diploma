from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import LessonInstance, LessonStatus
from app.schemas.lesson import (
    LessonCancelRequest, LessonMoveRequest,
    CancelByTeacherRequest, ReschedulePendingRequest,
)
from app.services.lessons import cancel_lesson, restore_lesson, move_lesson, cancel_by_teacher
from app.services.recommender import recommend_assignments
from app.services.split import try_split
from app.services.swap import try_swap
from app.services.candidates import get_required_capacity, get_lesson_type, get_original_classroom

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.post("/{lesson_id}/cancel")
async def cancel_lesson_endpoint(
    lesson_id: int,
    data: LessonCancelRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    lesson = await cancel_lesson(db, lesson_id, data.mode)
    if not lesson:
        raise api_error(404, "lesson_not_found", "Lesson not found")
    return {"id": lesson.id, "status": lesson.status.value}


@router.post("/{lesson_id}/restore")
async def restore_lesson_endpoint(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    lesson = await restore_lesson(db, lesson_id)
    if not lesson:
        raise api_error(404, "lesson_not_found", "Lesson not found")
    return {"id": lesson.id, "status": lesson.status.value}


@router.post("/{lesson_id}/move")
async def move_lesson_endpoint(
    lesson_id: int,
    data: LessonMoveRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    lesson = await move_lesson(db, lesson_id, data.classroom_id)
    if not lesson:
        raise api_error(404, "lesson_not_found", "Lesson not found")
    return {"id": lesson.id, "classroom_id": lesson.classroom_id, "status": lesson.status.value}


@router.post("/cancel-by-teacher")
async def cancel_by_teacher_endpoint(
    data: CancelByTeacherRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    cancelled = await cancel_by_teacher(db, data.teacher_id, data.date_from, data.date_to, data.comment)
    return {"cancelled_count": len(cancelled), "lesson_ids": [l.id for l in cancelled]}


@router.post("/reschedule-pending")
async def reschedule_pending_endpoint(
    data: ReschedulePendingRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    if data.lesson_ids:
        lesson_ids = data.lesson_ids
    else:
        stmt = select(LessonInstance.id).where(
            LessonInstance.status == LessonStatus.awaiting_reschedule
        )
        result = await db.execute(stmt)
        lesson_ids = list(result.scalars().all())

    if not lesson_ids:
        return {"recommendations": []}

    recommendations = await recommend_assignments(db, lesson_ids)

    for rec in recommendations:
        if rec.assignment_type == "none":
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
