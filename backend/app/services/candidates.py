from __future__ import annotations
from datetime import date, datetime

from sqlalchemy import select, and_, func, literal
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Classroom, LessonInstance, LessonTemplate, LessonTemplateTeacher,
    LessonTemplateGroup, Group, Discipline, Booking, BookingStatus,
    Incident, IncidentClassroom, IncidentStatus,
    LessonStatus, LessonType,
)
from app.core.config import settings


TYPE_COMPATIBILITY: dict[str, set[str]] = {
    "practice": {"practice", "lab"},
    "lecture": {"lecture"},
    "lab": {"lab"},
}

LECTURE_FALLBACK: set[str] = {"practice"}


def is_type_compatible(lesson_type: str, room_type: str) -> tuple[bool, bool]:
    allowed = TYPE_COMPATIBILITY.get(lesson_type, set())
    if room_type in allowed:
        return True, False
    if lesson_type == "lecture" and room_type in LECTURE_FALLBACK:
        return True, True
    return False, False


async def _is_classroom_blocked_by_incident(
    session: AsyncSession, classroom_id: int, target_date: date
) -> bool:
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(settings.TIMEZONE)
    day_start = datetime.combine(target_date, datetime.min.time(), tzinfo=tz)
    day_end = datetime.combine(target_date, datetime.max.time(), tzinfo=tz)

    stmt = (
        select(IncidentClassroom.incident_id)
        .join(Incident, IncidentClassroom.incident_id == Incident.id)
        .where(
            and_(
                IncidentClassroom.classroom_id == classroom_id,
                Incident.status == IncidentStatus.active,
                Incident.starts_at <= day_end,
                Incident.ends_at >= day_start,
            )
        )
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None


async def _is_classroom_booked(
    session: AsyncSession, classroom_id: int, target_date: date, pair_number: int
) -> bool:
    stmt = (
        select(Booking.id)
        .where(
            and_(
                Booking.classroom_id == classroom_id,
                Booking.date == target_date,
                Booking.status == BookingStatus.confirmed,
            )
        )
        .limit(1)
    )
    result = await session.execute(stmt)
    booking = result.scalar_one_or_none()
    if booking is None:
        return False
    stmt2 = select(Booking.pair_numbers).where(Booking.id == booking)
    result2 = await session.execute(stmt2)
    pair_numbers = result2.scalar_one_or_none()
    if pair_numbers is None:
        return False
    return pair_number in pair_numbers


async def get_free_classrooms(
    session: AsyncSession,
    target_date: date,
    pair_number: int,
    lesson_type: str,
    required_capacity: int,
    exclude_classroom_ids: list[int] | None = None,
) -> list[tuple[Classroom, bool]]:
    occupied_lesson_stmt = select(LessonInstance.classroom_id).where(
        and_(
            LessonInstance.date == target_date,
            LessonInstance.pair_number == pair_number,
            LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            LessonInstance.classroom_id.isnot(None),
        )
    )
    result = await session.execute(occupied_lesson_stmt)
    occupied_by_lessons = set(result.scalars().all())

    stmt = select(Classroom).where(
        Classroom.capacity >= required_capacity * (1 - settings.TOLERANCE),
    )
    if exclude_classroom_ids:
        stmt = stmt.where(Classroom.id.notin_(exclude_classroom_ids))

    result = await session.execute(stmt)
    all_classrooms = list(result.scalars().all())

    filtered = []
    for c in all_classrooms:
        if c.id in occupied_by_lessons:
            continue
        if await _is_classroom_booked(session, c.id, target_date, pair_number):
            continue
        if await _is_classroom_blocked_by_incident(session, c.id, target_date):
            continue
        compatible, is_fallback = is_type_compatible(lesson_type, c.room_type)
        if compatible:
            filtered.append((c, is_fallback))

    return filtered


async def get_required_capacity(session: AsyncSession, lesson: LessonInstance) -> int:
    stmt = (
        select(LessonTemplateGroup.group_id)
        .where(LessonTemplateGroup.template_id == lesson.template_id)
    )
    result = await session.execute(stmt)
    group_ids = result.scalars().all()

    if not group_ids:
        return 25

    stmt2 = select(func.sum(Group.student_count)).where(Group.id.in_(group_ids))
    result2 = await session.execute(stmt2)
    total = result2.scalar()
    return total or 25


async def get_lesson_type(session: AsyncSession, lesson: LessonInstance) -> str:
    stmt = select(LessonTemplate.lesson_type).where(LessonTemplate.id == lesson.template_id)
    result = await session.execute(stmt)
    lt = result.scalar_one_or_none()
    return lt.value if lt else "practice"


async def get_original_classroom(session: AsyncSession, lesson: LessonInstance) -> Classroom | None:
    cid = lesson.original_classroom_id or lesson.classroom_id
    if cid is None:
        return None
    stmt = select(Classroom).where(Classroom.id == cid)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
