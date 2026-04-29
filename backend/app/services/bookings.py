from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import Sequence

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Booking, BookingStatus, Classroom, LessonInstance, LessonStatus,
    LessonTemplate, LessonTemplateTeacher, Teacher, Discipline,
    ChangeLog, ActionType, EntityType,
)
from app.schemas.booking import (
    BookingCreate, BookingConflictDetail, BookingConflictError,
)
from app.services.candidates import get_free_classrooms
from app.services.cost import compute_cost, get_daily_load
from app.core.config import settings


async def suggest_classrooms(
    session: AsyncSession,
    target_date: date,
    pair_numbers: list[int],
    expected_capacity: int,
    required_room_type: str | None = None,
    required_equipment: list[str] | None = None,
) -> list[dict]:
    lt = required_room_type or "practice"
    required_equipment = set(required_equipment or [])

    # Candidate classroom must be available in every requested pair.
    pair_candidates: list[dict[int, tuple[Classroom, bool]]] = []
    for pair_num in pair_numbers:
        candidates = await get_free_classrooms(
            session, target_date, pair_num, lt, expected_capacity
        )
        pair_candidates.append({c.id: (c, is_fallback) for c, is_fallback in candidates})

    if not pair_candidates:
        return []

    common_ids = set(pair_candidates[0].keys())
    for candidate_map in pair_candidates[1:]:
        common_ids &= set(candidate_map.keys())

    if not common_ids:
        return []

    from app.config.assignment_weights import OVER_PENALTY, W_CAPACITY

    results = []
    for classroom_id in common_ids:
        classroom, is_fallback = pair_candidates[0][classroom_id]
        classroom_equipment = set(classroom.equipment or [])
        if required_equipment and not required_equipment.issubset(classroom_equipment):
            continue

        daily_load = await get_daily_load(session, classroom.id, target_date)
        cost_val, breakdown = compute_cost(
            classroom, None, expected_capacity, lt, is_fallback, None, daily_load
        )
        if classroom.capacity and classroom.capacity > expected_capacity:
            capacity_over_weight = W_CAPACITY * OVER_PENALTY * 3
            over_diff = classroom.capacity - expected_capacity
            cost_val += capacity_over_weight * over_diff - W_CAPACITY * OVER_PENALTY * over_diff

        results.append({
            "classroom_id": classroom.id,
            "number": classroom.number,
            "building": classroom.building,
            "floor": classroom.floor,
            "capacity": classroom.capacity,
            "room_type": classroom.room_type,
            "total_cost": cost_val,
            "short_reason": _short_reason(breakdown),
        })

    sorted_results = sorted(results, key=lambda x: x["total_cost"])
    return sorted_results[:10]


def _short_reason(breakdown: list[dict]) -> str:
    significant = [b for b in breakdown if b["value"] > 0]
    if not significant:
        return "Оптимальный вариант"
    return ", ".join(b["comment"] for b in significant[:3])


async def check_booking_conflicts(
    session: AsyncSession,
    classroom_id: int,
    target_date: date,
    pair_numbers: list[int],
) -> list[BookingConflictDetail]:
    conflicts = []
    for pn in pair_numbers:
        stmt = select(LessonInstance).where(
            and_(
                LessonInstance.classroom_id == classroom_id,
                LessonInstance.date == target_date,
                LessonInstance.pair_number == pn,
                LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            )
        )
        result = await session.execute(stmt)
        lesson = result.scalar_one_or_none()
        if lesson:
            tpl_stmt = select(LessonTemplate).where(LessonTemplate.id == lesson.template_id)
            tpl_result = await session.execute(tpl_stmt)
            tpl = tpl_result.scalar_one_or_none()

            discipline_name = None
            if tpl:
                disc_stmt = select(Discipline).where(Discipline.id == tpl.discipline_id)
                disc_result = await session.execute(disc_stmt)
                disc = disc_result.scalar_one_or_none()
                discipline_name = disc.name if disc else None

            teacher_names = []
            if tpl:
                t_stmt = (
                    select(Teacher.full_name)
                    .join(LessonTemplateTeacher, LessonTemplateTeacher.teacher_id == Teacher.id)
                    .where(LessonTemplateTeacher.template_id == tpl.id)
                )
                t_result = await session.execute(t_stmt)
                teacher_names = list(t_result.scalars().all())

            conflicts.append(BookingConflictDetail(
                pair_number=pn,
                lesson={"id": lesson.id, "discipline": discipline_name, "teachers": teacher_names},
            ))
            continue

        booking_stmt = (
            select(Booking.id, Booking.title, Booking.pair_numbers)
            .where(
                and_(
                    Booking.classroom_id == classroom_id,
                    Booking.date == target_date,
                    Booking.status == BookingStatus.confirmed,
                )
            )
        )
        booking_result = await session.execute(booking_stmt)
        booking_rows = booking_result.all()
        for booking_id, booking_title, booking_pairs in booking_rows:
            if pn in (booking_pairs or []):
                conflicts.append(BookingConflictDetail(
                    pair_number=pn,
                    lesson={"id": None, "discipline": f"Booking: {booking_title}", "teachers": []},
                ))
                break
    return conflicts


async def create_booking(session: AsyncSession, data: BookingCreate) -> Booking | BookingConflictError:
    if data.classroom_id is not None:
        conflicts = await check_booking_conflicts(
            session, data.classroom_id, data.date, data.pair_numbers
        )
        if conflicts:
            return BookingConflictError(conflicts=conflicts)

    booking = Booking(
        classroom_id=data.classroom_id,
        date=data.date,
        pair_numbers=data.pair_numbers,
        title=data.title,
        description=data.description,
        organizer=data.organizer,
        expected_capacity=data.expected_capacity,
        required_room_type=data.required_room_type,
        status=BookingStatus.confirmed,
    )
    session.add(booking)
    await session.flush()

    log = ChangeLog(
        entity_type=EntityType.booking,
        entity_id=booking.id,
        action=ActionType.create_booking,
        payload_after={"title": data.title, "classroom_id": data.classroom_id},
    )
    session.add(log)

    await session.commit()
    await session.refresh(booking)
    return booking


async def create_draft_booking_with_reschedule(
    session: AsyncSession, data: BookingCreate
) -> dict:
    if data.classroom_id is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="classroom_id required for with-reschedule")

    conflicts = await check_booking_conflicts(
        session, data.classroom_id, data.date, data.pair_numbers
    )

    expires_at = datetime.utcnow() + timedelta(minutes=settings.BOOKING_DRAFT_TTL_MIN)
    booking = Booking(
        classroom_id=data.classroom_id,
        date=data.date,
        pair_numbers=data.pair_numbers,
        title=data.title,
        description=data.description,
        organizer=data.organizer,
        expected_capacity=data.expected_capacity,
        required_room_type=data.required_room_type,
        status=BookingStatus.draft,
        expires_at=expires_at,
    )
    session.add(booking)
    await session.flush()

    conflict_lesson_ids = [c.lesson["id"] for c in conflicts if c.lesson]
    from app.services.recommender import recommend_assignments
    recommendations = []
    if conflict_lesson_ids:
        recommendations = await recommend_assignments(session, conflict_lesson_ids)

    await session.commit()
    await session.refresh(booking)

    return {
        "draft_booking": booking,
        "recommendations": recommendations,
    }


async def confirm_draft_booking(session: AsyncSession, draft_id: int, assignments: list[dict]) -> Booking | None:
    stmt = select(Booking).where(Booking.id == draft_id, Booking.status == BookingStatus.draft)
    result = await session.execute(stmt)
    booking = result.scalar_one_or_none()
    if not booking:
        return None

    if booking.expires_at and datetime.utcnow() > booking.expires_at:
        await session.delete(booking)
        await session.commit()
        return None

    from app.services.lessons import apply_assignment
    for assignment in assignments:
        success = await apply_assignment(session, assignment)
        if not success:
            await session.rollback()
            return None

    booking.status = BookingStatus.confirmed
    await session.commit()
    await session.refresh(booking)
    return booking


async def delete_booking(session: AsyncSession, booking_id: int) -> bool:
    stmt = select(Booking).where(Booking.id == booking_id)
    result = await session.execute(stmt)
    booking = result.scalar_one_or_none()
    if not booking:
        return False
    await session.delete(booking)
    await session.commit()
    return True
