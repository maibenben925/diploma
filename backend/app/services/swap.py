from datetime import date
from typing import Sequence

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Classroom, LessonInstance, LessonStatus, LessonTemplate, LessonTemplateGroup, Group
from app.services.candidates import is_type_compatible, get_required_capacity, get_lesson_type
from app.config.assignment_weights import SWAP_PENALTY


async def try_swap(
    session: AsyncSession,
    lesson_big: LessonInstance,
    lesson_type_big: str,
    required_capacity_big: int,
    original_classroom: Classroom | None,
) -> dict | None:
    occupied_stmt = select(LessonInstance).where(
        and_(
            LessonInstance.date == lesson_big.date,
            LessonInstance.pair_number == lesson_big.pair_number,
            LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            LessonInstance.classroom_id.isnot(None),
        )
    )
    occ_result = await session.execute(occupied_stmt)
    occupying_lessons = list(occ_result.scalars().all())

    best_swap = None
    best_cost = float("inf")

    for occ_lesson in occupying_lessons:
        if occ_lesson.classroom_id is None:
            continue

        c_big_stmt = select(Classroom).where(Classroom.id == occ_lesson.classroom_id)
        c_big_result = await session.execute(c_big_stmt)
        c_big = c_big_result.scalar_one_or_none()
        if c_big is None:
            continue

        if c_big.capacity is None or c_big.capacity < required_capacity_big:
            continue

        compatible, is_fallback = is_type_compatible(lesson_type_big, c_big.room_type)
        if not compatible:
            continue

        occ_req_cap = await get_required_capacity(session, occ_lesson)
        if c_big.capacity == 0:
            continue
        if occ_req_cap > c_big.capacity * settings.SMALL_LOAD_RATIO:
            continue

        lt_occ = await get_lesson_type(session, occ_lesson)

        from app.services.candidates import get_free_classrooms
        free_small = await get_free_classrooms(
            session, occ_lesson.date, occ_lesson.pair_number, lt_occ, occ_req_cap
        )

        for c_small, is_fb in free_small:
            from app.services.cost import compute_cost, get_daily_load
            load_big = await get_daily_load(session, c_big.id, lesson_big.date)
            load_small = await get_daily_load(session, c_small.id, occ_lesson.date)

            cost_big, _ = compute_cost(c_big, original_classroom, required_capacity_big, lesson_type_big, is_fallback, None, load_big)
            cost_small, _ = compute_cost(c_small, c_big, occ_req_cap, lt_occ, is_fb, None, load_small)
            total = cost_big + cost_small + SWAP_PENALTY

            if total < best_cost:
                best_cost = total
                best_swap = {
                    "assignment_type": "swap",
                    "suggested_classroom_id": c_big.id,
                    "swap_with_lesson_id": occ_lesson.id,
                    "swap_target_classroom_id": c_small.id,
                    "total_cost": total,
                }

    return best_swap
