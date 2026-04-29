from __future__ import annotations
from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChangeLog, ActionType, EntityType
from app.schemas.changelog import ChangeLogRead


async def log_change(
    session: AsyncSession,
    entity_type: str,
    entity_id: int,
    action: str,
    payload_before: dict | None = None,
    payload_after: dict | None = None,
    comment: str | None = None,
) -> ChangeLog:
    entry = ChangeLog(
        entity_type=EntityType(entity_type),
        entity_id=entity_id,
        action=ActionType(action),
        payload_before=payload_before,
        payload_after=payload_after,
        comment=comment,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_changelog(
    session: AsyncSession,
    entity_type: str | None = None,
    entity_id: int | None = None,
    action: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[ChangeLog]:
    stmt = select(ChangeLog).order_by(ChangeLog.created_at.desc())

    if entity_type:
        stmt = stmt.where(ChangeLog.entity_type == EntityType(entity_type))
    if entity_id is not None:
        stmt = stmt.where(ChangeLog.entity_id == entity_id)
    if action:
        stmt = stmt.where(ChangeLog.action == ActionType(action))

    stmt = stmt.offset(offset).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def revert_change(session: AsyncSession, changelog_id: int) -> bool:
    stmt = select(ChangeLog).where(ChangeLog.id == changelog_id)
    result = await session.execute(stmt)
    entry = result.scalar_one_or_none()
    if not entry:
        return False

    before = entry.payload_before
    after = entry.payload_after
    if not before or not after:
        return False

    if entry.entity_type == EntityType.lesson_instance:
        from app.db.models import LessonInstance
        stmt2 = select(LessonInstance).where(LessonInstance.id == entry.entity_id)
        result2 = await session.execute(stmt2)
        lesson = result2.scalar_one_or_none()
        if not lesson:
            return False

        if "status" in before:
            from app.db.models import LessonStatus
            lesson.status = LessonStatus(before["status"])
        if "classroom_id" in before:
            lesson.classroom_id = before["classroom_id"]

        await session.commit()
        return True

    return False
