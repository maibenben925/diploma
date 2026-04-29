from __future__ import annotations
import re
import logging
from datetime import datetime, date, timedelta
from typing import Sequence

import httpx
from icalendar import Calendar
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.config import settings
from app.db.models import (
    Classroom, Group, Teacher, Discipline,
    LessonTemplate, LessonTemplateTeacher, LessonTemplateGroup,
    LessonType, normalize_name,
)

logger = logging.getLogger("ical_import")

PAIR_SLOTS = {
    1: ("09:00", "10:35"),
    2: ("10:50", "12:25"),
    3: ("12:40", "14:15"),
    4: ("14:30", "16:05"),
    5: ("16:20", "17:55"),
    6: ("18:00", "19:25"),
    7: ("19:35", "21:00"),
}

PAIR_START_TIMES = {i: s[0] for i, s in PAIR_SLOTS.items()}

SUMMARY_RE = re.compile(
    r"^(.+?)\s*\((.+?)\)\s*\[(.+?)\]\s*$"
)

LESSON_TYPE_MAP = {
    "Лекции": LessonType.lecture,
    "Лек": LessonType.lecture,
    "Лекции": LessonType.lecture,
    "Практические": LessonType.practice,
    "Пр": LessonType.practice,
    "Прак": LessonType.practice,
    "Практика": LessonType.practice,
    "Лабораторные": LessonType.lab,
    "Лаб": LessonType.lab,
    "Лабы": LessonType.lab,
}


def parse_summary(summary: str) -> tuple[str, LessonType, list[str]]:
    m = SUMMARY_RE.match(summary.strip())
    if not m:
        logger.warning("Cannot parse SUMMARY: %s", summary)
        return summary.strip(), LessonType.practice, []

    discipline_name = m.group(1).strip()
    type_str = m.group(2).strip()
    teachers_str = m.group(3).strip()

    lesson_type = LESSON_TYPE_MAP.get(type_str, LessonType.practice)
    if type_str not in LESSON_TYPE_MAP:
        logger.warning("Unknown lesson type '%s' in SUMMARY: %s, defaulting to practice", type_str, summary)

    teachers = [t.strip() for t in teachers_str.split(";") if t.strip()]
    return discipline_name, lesson_type, teachers


def map_time_to_pair(dt: datetime, tolerance_min: int = 5) -> tuple[int, bool]:
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(settings.TIMEZONE)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    local_time = dt.astimezone(tz).time()

    for pair_num, (start_str, _) in PAIR_SLOTS.items():
        h, m_ = map(int, start_str.split(":"))
        start_sec = h * 3600 + m_ * 60
        dt_sec = local_time.hour * 3600 + local_time.minute * 60 + local_time.second
        diff = abs(dt_sec - start_sec)
        if diff <= tolerance_min * 60:
            return pair_num, False

    return 0, True


async def _get_or_create_classroom(session: AsyncSession, location: str) -> Classroom:
    from app.db.models.classroom import parse_classroom_number
    location = location.strip()
    stmt = select(Classroom).where(Classroom.number == location)
    result = await session.execute(stmt)
    classroom = result.scalar_one_or_none()
    if classroom:
        return classroom
    building, floor = parse_classroom_number(location)
    classroom = Classroom(
        number=location,
        building=building,
        floor=floor,
        capacity=None,
        room_type="practice",
        equipment=[],
        needs_review=True,
    )
    session.add(classroom)
    await session.flush()
    return classroom


async def _get_or_create_teacher(session: AsyncSession, full_name: str) -> Teacher:
    stmt = select(Teacher).where(Teacher.full_name == full_name)
    result = await session.execute(stmt)
    teacher = result.scalar_one_or_none()
    if teacher:
        return teacher
    teacher = Teacher(full_name=full_name)
    session.add(teacher)
    await session.flush()
    return teacher


async def _get_or_create_discipline(session: AsyncSession, name: str) -> Discipline:
    stmt = select(Discipline).where(Discipline.name == name)
    result = await session.execute(stmt)
    disc = result.scalar_one_or_none()
    if disc:
        return disc
    disc = Discipline(name=name, required_equipment=[])
    session.add(disc)
    await session.flush()
    return disc


async def _get_or_create_group(session: AsyncSession, code: str) -> Group:
    stmt = select(Group).where(Group.code == code)
    result = await session.execute(stmt)
    group = result.scalar_one_or_none()
    if group:
        return group
    group = Group(code=code, student_count=25)
    session.add(group)
    await session.flush()
    return group


async def import_group(session: AsyncSession, group_code: str) -> int:
    url = f"{settings.ICAL_BASE_URL}/{group_code}"
    logger.info("Fetching ical for group %s from %s", group_code, url)

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        ical_data = resp.text

    cal = Calendar.from_ical(ical_data)
    group_obj = await _get_or_create_group(session, group_code)
    count = 0

    for component in cal.walk():
        if component.name != "VEVENT":
            continue
        try:
            uid = str(component.get("UID", ""))
            summary = str(component.get("SUMMARY", ""))
            location = str(component.get("LOCATION", ""))
            dtstart = component.get("DTSTART").dt if component.get("DTSTART") else None
            dtend = component.get("DTEND").dt if component.get("DTEND") else None
            rrule = component.get("RRULE")

            if not uid or not dtstart:
                logger.warning("Skipping VEVENT without UID or DTSTART in group %s", group_code)
                continue

            discipline_name, lesson_type, teacher_names = parse_summary(summary)

            discipline = await _get_or_create_discipline(session, discipline_name)

            classroom = None
            if location:
                classroom = await _get_or_create_classroom(session, location)

            if isinstance(dtstart, datetime):
                pair_number, non_standard = map_time_to_pair(dtstart)
                day_of_week = dtstart.weekday() + 1
                start_date = dtstart.date()
            elif isinstance(dtstart, date):
                pair_number = 0
                non_standard = True
                day_of_week = dtstart.weekday() + 1
                start_date = dtstart
            else:
                continue

            end_date = None
            if rrule:
                until = rrule.get("UNTIL")
                if until:
                    if isinstance(until[0], datetime):
                        end_date = until[0].date()
                    elif isinstance(until[0], date):
                        end_date = until[0]

            rrule_str = None
            if rrule:
                rrule_str = str(rrule.to_ical().decode("utf-8"))

            stmt = select(LessonTemplate).where(LessonTemplate.uid == uid)
            result = await session.execute(stmt)
            template = result.scalar_one_or_none()

            if template:
                template.discipline_id = discipline.id
                template.classroom_id = classroom.id if classroom else None
                template.pair_number = pair_number
                template.day_of_week = day_of_week
                template.lesson_type = lesson_type
                template.rrule = rrule_str
                template.start_date = start_date
                template.end_date = end_date
            else:
                template = LessonTemplate(
                    uid=uid,
                    discipline_id=discipline.id,
                    classroom_id=classroom.id if classroom else None,
                    pair_number=pair_number,
                    day_of_week=day_of_week,
                    lesson_type=lesson_type,
                    rrule=rrule_str,
                    start_date=start_date,
                    end_date=end_date,
                )
                session.add(template)
                await session.flush()

            await session.execute(
                LessonTemplateTeacher.__table__.delete().where(
                    LessonTemplateTeacher.template_id == template.id
                )
            )
            for tname in teacher_names:
                teacher = await _get_or_create_teacher(session, tname)
                session.add(LessonTemplateTeacher(template_id=template.id, teacher_id=teacher.id))

            await session.execute(
                LessonTemplateGroup.__table__.delete().where(
                    LessonTemplateGroup.template_id == template.id
                )
            )
            session.add(LessonTemplateGroup(template_id=template.id, group_id=group_obj.id))

            await session.flush()
            count += 1

        except Exception:
            logger.exception("Error processing VEVENT in group %s", group_code)

    await session.commit()
    logger.info("Imported %d templates for group %s", count, group_code)
    return count


async def import_all_groups(session: AsyncSession) -> dict[str, int]:
    results = {}
    for code in settings.GROUP_CODES:
        try:
            count = await import_group(session, code)
            results[code] = count
        except Exception:
            logger.exception("Failed to import group %s", code)
            results[code] = -1
    return results
