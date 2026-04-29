from __future__ import annotations
from datetime import date
from typing import Sequence

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    LessonInstance, LessonStatus, LessonTemplate, LessonTemplateTeacher,
    Teacher, Classroom, ChangeLog, ActionType, EntityType,
)
from app.services.candidates import get_free_classrooms


async def cancel_lesson(
    session: AsyncSession,
    lesson_id: int,
    mode: str = "cancel_only",
    comment: str = "",
) -> LessonInstance | None:
    stmt = select(LessonInstance).where(LessonInstance.id == lesson_id)
    result = await session.execute(stmt)
    lesson = result.scalar_one_or_none()
    if not lesson:
        return None

    before_status = lesson.status.value
    lesson.notes = comment or lesson.notes

    if mode == "cancel_and_mark_for_reschedule":
        lesson.status = LessonStatus.awaiting_reschedule
    else:
        lesson.status = LessonStatus.cancelled

    log = ChangeLog(
        entity_type=EntityType.lesson_instance,
        entity_id=lesson.id,
        action=ActionType.cancel,
        payload_before={"status": before_status},
        payload_after={"status": lesson.status.value},
        comment=comment,
    )
    session.add(log)
    await session.commit()
    await session.refresh(lesson)
    return lesson


async def restore_lesson(
    session: AsyncSession, lesson_id: int
) -> LessonInstance | None:
    stmt = select(LessonInstance).where(LessonInstance.id == lesson_id)
    result = await session.execute(stmt)
    lesson = result.scalar_one_or_none()
    if not lesson:
        return None

    before_status = lesson.status.value
    lesson.status = LessonStatus.scheduled

    log = ChangeLog(
        entity_type=EntityType.lesson_instance,
        entity_id=lesson.id,
        action=ActionType.restore,
        payload_before={"status": before_status},
        payload_after={"status": "scheduled"},
    )
    session.add(log)
    await session.commit()
    await session.refresh(lesson)
    return lesson


async def move_lesson(
    session: AsyncSession, lesson_id: int, classroom_id: int, comment: str = ""
) -> LessonInstance | None:
    stmt = select(LessonInstance).where(LessonInstance.id == lesson_id)
    result = await session.execute(stmt)
    lesson = result.scalar_one_or_none()
    if not lesson:
        return None

    occupied = select(LessonInstance).where(
        and_(
            LessonInstance.date == lesson.date,
            LessonInstance.pair_number == lesson.pair_number,
            LessonInstance.classroom_id == classroom_id,
            LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            LessonInstance.id != lesson_id,
        )
    )
    occ_result = await session.execute(occupied)
    if occ_result.scalar_one_or_none():
        from fastapi import HTTPException
        raise HTTPException(status_code=409, detail="Target classroom is occupied in this slot")

    before_classroom = lesson.classroom_id
    if not lesson.original_classroom_id and before_classroom != classroom_id:
        lesson.original_classroom_id = before_classroom
    lesson.classroom_id = classroom_id
    lesson.status = LessonStatus.moved

    log = ChangeLog(
        entity_type=EntityType.lesson_instance,
        entity_id=lesson.id,
        action=ActionType.move,
        payload_before={"classroom_id": before_classroom},
        payload_after={"classroom_id": classroom_id},
        comment=comment,
    )
    session.add(log)
    await session.commit()
    await session.refresh(lesson)
    return lesson


async def cancel_by_teacher(
    session: AsyncSession,
    teacher_id: int,
    date_from: date,
    date_to: date,
    comment: str = "",
) -> list[LessonInstance]:
    tpl_ids_stmt = (
        select(LessonTemplateTeacher.template_id)
        .where(LessonTemplateTeacher.teacher_id == teacher_id)
    )
    tpl_result = await session.execute(tpl_ids_stmt)
    template_ids = list(tpl_result.scalars().all())

    if not template_ids:
        return []

    stmt = select(LessonInstance).where(
        and_(
            LessonInstance.template_id.in_(template_ids),
            LessonInstance.date >= date_from,
            LessonInstance.date <= date_to,
            LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
        )
    )
    result = await session.execute(stmt)
    lessons = list(result.scalars().all())

    cancelled = []
    for lesson in lessons:
        before_status = lesson.status.value
        lesson.status = LessonStatus.cancelled

        log = ChangeLog(
            entity_type=EntityType.lesson_instance,
            entity_id=lesson.id,
            action=ActionType.cancel,
            payload_before={"status": before_status},
            payload_after={"status": "cancelled"},
            comment=comment or f"Cancel by teacher {teacher_id}",
        )
        session.add(log)
        cancelled.append(lesson)

    await session.commit()
    return cancelled


async def apply_assignment(session: AsyncSession, assignment: dict) -> bool:
    lesson_id = assignment.get("lesson_id")
    classroom_id = assignment.get("classroom_id")
    assignment_type = assignment.get("assignment_type", "direct")

    stmt = select(LessonInstance).where(LessonInstance.id == lesson_id)
    result = await session.execute(stmt)
    lesson = result.scalar_one_or_none()
    if not lesson:
        return False

    occupied = select(LessonInstance).where(
        and_(
            LessonInstance.date == lesson.date,
            LessonInstance.pair_number == lesson.pair_number,
            LessonInstance.classroom_id == classroom_id,
            LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            LessonInstance.id != lesson_id,
        )
    )
    occ_result = await session.execute(occupied)
    if occ_result.scalar_one_or_none():
        return False

    before_classroom = lesson.classroom_id
    if not lesson.original_classroom_id:
        lesson.original_classroom_id = before_classroom
    lesson.classroom_id = classroom_id
    lesson.status = LessonStatus.moved

    if assignment_type == "split":
        lesson.secondary_classroom_id = assignment.get("secondary_classroom_id")
        secondary_id = assignment.get("secondary_classroom_id")
        if secondary_id:
            cl_stmt = select(Classroom).where(Classroom.id == secondary_id)
            cl_result = await session.execute(cl_stmt)
            cl = cl_result.scalar_one_or_none()
            lesson.notes = f"Разделение: группа также занимает {cl.number if cl else secondary_id}"

        log_action = ActionType.split
    elif assignment_type == "swap":
        swap_lesson_id = assignment.get("swap_with_lesson_id")
        swap_target_classroom = assignment.get("swap_target_classroom_id")
        if swap_lesson_id and swap_target_classroom:
            swap_stmt = select(LessonInstance).where(LessonInstance.id == swap_lesson_id)
            swap_result = await session.execute(swap_stmt)
            swap_lesson = swap_result.scalar_one_or_none()
            if swap_lesson:
                swap_before = swap_lesson.classroom_id
                if not swap_lesson.original_classroom_id:
                    swap_lesson.original_classroom_id = swap_before
                swap_lesson.classroom_id = swap_target_classroom
                swap_lesson.status = LessonStatus.moved

                swap_log = ChangeLog(
                    entity_type=EntityType.lesson_instance,
                    entity_id=swap_lesson.id,
                    action=ActionType.swap,
                    payload_before={"classroom_id": swap_before},
                    payload_after={"classroom_id": swap_target_classroom},
                )
                session.add(swap_log)
        log_action = ActionType.swap
    else:
        log_action = ActionType.move

    log = ChangeLog(
        entity_type=EntityType.lesson_instance,
        entity_id=lesson.id,
        action=log_action,
        payload_before={"classroom_id": before_classroom},
        payload_after={"classroom_id": classroom_id},
    )
    session.add(log)
    await session.flush()
    return True
