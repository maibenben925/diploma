from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.security import verify_admin_token
from app.db.models import (
    Classroom, Group, Teacher, LessonInstance, LessonTemplate,
    Incident, IncidentStatus, Booking,
)
from app.services.ical_importer import import_group, import_all_groups
from app.services.materializer import materialize
from app.services.changelog import get_changelog, revert_change

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/import/ical")
async def import_ical(
    group_codes: list[str] | None = None,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    if group_codes:
        results = {}
        for code in group_codes:
            count = await import_group(db, code)
            results[code] = count
    else:
        results = await import_all_groups(db)

    await materialize(db)

    return {"imported": results}


@router.post("/materialize")
async def force_materialize(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    count = await materialize(db)
    return {"created_instances": count}


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    classroom_count = await db.execute(select(func.count(Classroom.id)))
    group_count = await db.execute(select(func.count(Group.id)))
    teacher_count = await db.execute(select(func.count(Teacher.id)))
    template_count = await db.execute(select(func.count(LessonTemplate.id)))
    instance_count = await db.execute(select(func.count(LessonInstance.id)))
    active_incidents = await db.execute(
        select(func.count(Incident.id)).where(Incident.status == IncidentStatus.active)
    )
    booking_count = await db.execute(select(func.count(Booking.id)))

    return {
        "classrooms": classroom_count.scalar(),
        "groups": group_count.scalar(),
        "teachers": teacher_count.scalar(),
        "templates": template_count.scalar(),
        "lesson_instances": instance_count.scalar(),
        "active_incidents": active_incidents.scalar(),
        "bookings": booking_count.scalar(),
    }


@router.post("/changelog/{changelog_id}/revert")
async def revert_changelog_entry(
    changelog_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    success = await revert_change(db, changelog_id)
    if not success:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Cannot revert this change")
    return {"reverted": changelog_id}
