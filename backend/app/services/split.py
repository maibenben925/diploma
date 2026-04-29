from __future__ import annotations
from datetime import date
from typing import Sequence

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import Classroom, LessonInstance, LessonStatus, LessonType
from app.services.candidates import is_type_compatible
from app.config.assignment_weights import SPLIT_PENALTY


def _get_room_number_part(number: str) -> int | None:
    parts = number.split("-")
    if len(parts) != 2:
        return None
    try:
        return int(parts[1])
    except ValueError:
        return None


def are_neighbors(c1: Classroom, c2: Classroom) -> bool:
    if c1.building != c2.building:
        return False
    if c1.floor != c2.floor:
        return False
    n1 = _get_room_number_part(c1.number)
    n2 = _get_room_number_part(c2.number)
    if n1 is None or n2 is None:
        return False
    return abs(n1 - n2) <= settings.NEIGHBOR_DISTANCE


async def find_neighbor_pairs(
    session: AsyncSession,
    target_date: date,
    pair_number: int,
    lesson_type: str,
    required_capacity: int,
) -> list[tuple[Classroom, Classroom]]:
    stmt = select(Classroom).where(
        Classroom.capacity.isnot(None),
    )
    result = await session.execute(stmt)
    all_classrooms = list(result.scalars().all())

    suitable = []
    for c in all_classrooms:
        compatible, _ = is_type_compatible(lesson_type, c.room_type)
        if not compatible:
            continue

        occupied_stmt = select(LessonInstance).where(
            and_(
                LessonInstance.date == target_date,
                LessonInstance.pair_number == pair_number,
                LessonInstance.classroom_id == c.id,
                LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            )
        )
        occ_result = await session.execute(occupied_stmt)
        if occ_result.scalar_one_or_none():
            continue

        suitable.append(c)

    pairs = []
    for i, c1 in enumerate(suitable):
        for c2 in suitable[i + 1:]:
            if are_neighbors(c1, c2):
                if (c1.capacity or 0) + (c2.capacity or 0) >= required_capacity:
                    pairs.append((c1, c2))

    return pairs


async def try_split(
    session: AsyncSession,
    lesson: LessonInstance,
    lesson_type: str,
    required_capacity: int,
    original_classroom: Classroom | None,
) -> dict | None:
    if lesson_type not in ("practice", "lab"):
        return None
    if required_capacity <= settings.MIN_SPLIT_CAPACITY:
        return None

    pairs = await find_neighbor_pairs(
        session, lesson.date, lesson.pair_number, lesson_type, required_capacity
    )

    if not pairs:
        return None

    best = None
    best_cost = float("inf")

    for c1, c2 in pairs:
        from app.services.cost import compute_cost, get_daily_load
        load1 = await get_daily_load(session, c1.id, lesson.date)
        load2 = await get_daily_load(session, c2.id, lesson.date)
        cost1, _ = compute_cost(c1, original_classroom, required_capacity, lesson_type, False, None, load1)
        cost2, _ = compute_cost(c2, original_classroom, required_capacity, lesson_type, False, None, load2)
        avg_cost = (cost1 + cost2) / 2 + SPLIT_PENALTY
        if avg_cost < best_cost:
            best_cost = avg_cost
            best = (c1, c2)

    if best is None:
        return None

    return {
        "assignment_type": "split",
        "suggested_classroom_id": best[0].id,
        "secondary_classroom_id": best[1].id,
        "total_cost": best_cost,
    }
