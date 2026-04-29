from __future__ import annotations
import logging
from datetime import date, timedelta
from typing import Sequence

from dateutil.rrule import rrulestr
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    LessonTemplate, LessonInstance, LessonStatus,
)

logger = logging.getLogger(__name__)


def _rrule_to_dates(rrule_str: str, dtstart: date, horizon_end: date) -> list[date]:
    try:
        rule = rrulestr(rrule_str, dtstart=dtstart)
        return [d.date() if hasattr(d, "date") else d for d in rule.until(horizon_end)]
    except Exception:
        logger.warning("Failed to parse RRULE: %s", rrule_str)
        return []


async def materialize(session: AsyncSession, horizon_weeks: int | None = None) -> int:
    if horizon_weeks is None:
        horizon_weeks = settings.HORIZON_WEEKS

    today = date.today()
    horizon_end = today + timedelta(weeks=horizon_weeks)

    stmt = select(LessonTemplate).where(LessonTemplate.pair_number > 0)
    result = await session.execute(stmt)
    templates = result.scalars().all()

    created = 0

    for template in templates:
        if template.rrule and template.start_date:
            dates = _rrule_to_dates(template.rrule, template.start_date, horizon_end)
        else:
            if template.start_date and template.start_date >= today:
                dates = [template.start_date]
            else:
                dates = []

        for d in dates:
            if d < today:
                continue

            existing_stmt = select(LessonInstance).where(
                and_(
                    LessonInstance.template_id == template.id,
                    LessonInstance.date == d,
                )
            )
            existing_result = await session.execute(existing_stmt)
            existing = existing_result.scalar_one_or_none()

            if existing:
                if (
                    existing.status == LessonStatus.scheduled
                    and existing.incident_id is None
                    and existing.classroom_id == template.classroom_id
                ):
                    pass
                continue

            instance = LessonInstance(
                template_id=template.id,
                date=d,
                pair_number=template.pair_number,
                classroom_id=template.classroom_id,
                original_classroom_id=None,
                status=LessonStatus.scheduled,
                non_standard_time=False,
            )
            session.add(instance)
            created += 1

    await session.commit()
    logger.info("Materialized %d new lesson instances", created)
    return created
