from typing import Optional
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import Incident, IncidentClassroom, IncidentStatus, LessonInstance
from app.schemas.incident import IncidentCreate, IncidentRead, IncidentPreview, IncidentApplyRequest
from app.services.incidents import (
    preview_affected_lessons, create_incident,
    resolve_incident, cancel_incident,
)
from app.services.recommender import recommend_assignments

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post("/preview", response_model=IncidentPreview)
async def preview_incident(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    return await preview_affected_lessons(db, data)


@router.post("", response_model=IncidentRead)
async def create_incident_endpoint(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    incident = await create_incident(db, data)
    classroom_links = await db.execute(
        select(IncidentClassroom.classroom_id).where(IncidentClassroom.incident_id == incident.id)
    )
    affected = await db.execute(
        select(LessonInstance.id).where(LessonInstance.incident_id == incident.id)
    )
    return IncidentRead(
        id=incident.id,
        reason=incident.reason.value,
        description=incident.description,
        starts_at=incident.starts_at,
        ends_at=incident.ends_at,
        status=incident.status.value,
        created_at=incident.created_at,
        created_by=incident.created_by,
        classroom_ids=list(classroom_links.scalars().all()),
        affected_lesson_ids=list(affected.scalars().all()),
    )


@router.post("/{incident_id}/recommendations")
async def get_incident_recommendations(
    incident_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    stmt = select(Incident).where(Incident.id == incident_id)
    result = await db.execute(stmt)
    incident = result.scalar_one_or_none()
    if not incident:
        raise api_error(404, "incident_not_found", "Incident not found")

    affected = await db.execute(
        select(LessonInstance.id).where(LessonInstance.incident_id == incident_id)
    )
    lesson_ids = list(affected.scalars().all())
    if not lesson_ids:
        return []

    recommendations = await recommend_assignments(db, lesson_ids)
    return recommendations


@router.post("/{incident_id}/apply")
async def apply_incident_recommendations(
    incident_id: int,
    data: IncidentApplyRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    from app.services.lessons import apply_assignment
    applied = []
    async with db.begin():
        await db.execute(text("SET LOCAL TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
        for assignment in data.assignments:
            success = await apply_assignment(db, assignment)
            if not success:
                raise api_error(
                    409,
                    "apply_failed",
                    f"Failed to apply assignment for lesson {assignment.get('lesson_id')}",
                )
            applied.append({"lesson_id": assignment.get("lesson_id"), "success": True})
    return {"applied": applied}


@router.patch("/{incident_id}/resolve")
async def resolve_incident_endpoint(
    incident_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    incident = await resolve_incident(db, incident_id)
    if not incident:
        raise api_error(404, "incident_not_found", "Incident not found")
    return {"id": incident.id, "status": incident.status.value}


@router.delete("/{incident_id}")
async def cancel_incident_endpoint(
    incident_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    incident = await cancel_incident(db, incident_id)
    if not incident:
        raise api_error(404, "incident_not_found", "Incident not found")
    return {"id": incident.id, "status": incident.status.value}


@router.get("")
async def list_incidents(
    status: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Incident).order_by(Incident.created_at.desc())
    if status:
        stmt = stmt.where(Incident.status == IncidentStatus(status))
    if date_from:
        stmt = stmt.where(Incident.ends_at >= datetime.combine(date_from, time.min))
    if date_to:
        stmt = stmt.where(Incident.starts_at <= datetime.combine(date_to, time.max))
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    incidents = list(result.scalars().all())

    response = []
    for inc in incidents:
        cl = await db.execute(
            select(IncidentClassroom.classroom_id).where(IncidentClassroom.incident_id == inc.id)
        )
        al = await db.execute(
            select(LessonInstance.id).where(LessonInstance.incident_id == inc.id)
        )
        response.append({
            "id": inc.id,
            "reason": inc.reason.value,
            "description": inc.description,
            "starts_at": inc.starts_at.isoformat(),
            "ends_at": inc.ends_at.isoformat(),
            "status": inc.status.value,
            "created_at": inc.created_at.isoformat(),
            "created_by": inc.created_by,
            "classroom_ids": list(cl.scalars().all()),
            "affected_lesson_ids": list(al.scalars().all()),
        })
    return response
