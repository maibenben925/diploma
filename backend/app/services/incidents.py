from datetime import datetime
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    Incident, IncidentClassroom, IncidentReason, IncidentStatus,
    LessonInstance, LessonStatus, ChangeLog, ActionType, EntityType,
)
from app.schemas.incident import IncidentCreate, IncidentPreview


PAIR_START_HOURS = {1: 9, 2: 10, 3: 12, 4: 14, 5: 16, 6: 18, 7: 19}


async def preview_affected_lessons(
    session: AsyncSession, data: IncidentCreate
) -> IncidentPreview:
    classroom_ids = data.classroom_ids
    starts = data.starts_at
    ends = data.ends_at

    affected = []
    for cid in classroom_ids:
        stmt = select(LessonInstance).where(
            and_(
                LessonInstance.classroom_id == cid,
                LessonInstance.date >= starts.date(),
                LessonInstance.date <= ends.date(),
                LessonInstance.status.in_([LessonStatus.scheduled, LessonStatus.moved]),
            )
        )
        result = await session.execute(stmt)
        for li in result.scalars().all():
            pair_start = PAIR_START_HOURS.get(li.pair_number, 0)
            if pair_start == 0:
                affected.append({"id": li.id, "classroom_id": cid, "date": str(li.date), "pair_number": li.pair_number})
                continue
            lesson_dt = datetime.combine(li.date, datetime.min.time().replace(hour=pair_start))
            if starts <= lesson_dt <= ends:
                affected.append({"id": li.id, "classroom_id": cid, "date": str(li.date), "pair_number": li.pair_number})

    return IncidentPreview(affected_lessons=affected, classroom_ids=classroom_ids)


async def create_incident(session: AsyncSession, data: IncidentCreate) -> Incident:
    if data.reason == "other" and not data.description:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Description required for reason 'other'")

    incident = Incident(
        reason=IncidentReason(data.reason),
        description=data.description,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        status=IncidentStatus.active,
    )
    session.add(incident)
    await session.flush()

    for cid in data.classroom_ids:
        link = IncidentClassroom(incident_id=incident.id, classroom_id=cid)
        session.add(link)

    preview = await preview_affected_lessons(session, data)
    affected_ids = [l["id"] for l in preview.affected_lessons]
    for lid in affected_ids:
        stmt = select(LessonInstance).where(LessonInstance.id == lid)
        result = await session.execute(stmt)
        li = result.scalar_one_or_none()
        if li:
            li.incident_id = incident.id

    log = ChangeLog(
        entity_type=EntityType.incident,
        entity_id=incident.id,
        action=ActionType.create_incident,
        payload_after={"reason": data.reason, "classroom_ids": data.classroom_ids},
        comment=data.description,
    )
    session.add(log)

    await session.commit()
    await session.refresh(incident)
    return incident


async def resolve_incident(session: AsyncSession, incident_id: int) -> Incident | None:
    stmt = select(Incident).where(Incident.id == incident_id)
    result = await session.execute(stmt)
    incident = result.scalar_one_or_none()
    if not incident:
        return None
    incident.status = IncidentStatus.resolved

    log = ChangeLog(
        entity_type=EntityType.incident,
        entity_id=incident.id,
        action=ActionType.resolve_incident,
        payload_before={"status": "active"},
        payload_after={"status": "resolved"},
    )
    session.add(log)
    await session.commit()
    await session.refresh(incident)
    return incident


async def cancel_incident(session: AsyncSession, incident_id: int) -> Incident | None:
    stmt = select(Incident).where(Incident.id == incident_id)
    result = await session.execute(stmt)
    incident = result.scalar_one_or_none()
    if not incident:
        return None

    stmt2 = select(LessonInstance).where(LessonInstance.incident_id == incident_id)
    result2 = await session.execute(stmt2)
    for li in result2.scalars().all():
        li.incident_id = None
        if li.status == LessonStatus.awaiting_reschedule:
            li.status = LessonStatus.scheduled

    incident.status = IncidentStatus.cancelled
    await session.commit()
    await session.refresh(incident)
    return incident
