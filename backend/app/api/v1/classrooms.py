from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import Classroom
from app.schemas.classroom import ClassroomCreate, ClassroomUpdate, ClassroomRead

router = APIRouter(prefix="/classrooms", tags=["classrooms"])


@router.get("", response_model=list[ClassroomRead])
async def list_classrooms(
    building: Optional[str] = None,
    floor: Optional[int] = None,
    room_type: Optional[str] = None,
    needs_review: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Classroom)
    if building:
        stmt = stmt.where(Classroom.building == building)
    if floor is not None:
        stmt = stmt.where(Classroom.floor == floor)
    if room_type:
        stmt = stmt.where(Classroom.room_type == room_type)
    if needs_review is not None:
        stmt = stmt.where(Classroom.needs_review == needs_review)
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{classroom_id}", response_model=ClassroomRead)
async def get_classroom(classroom_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Classroom).where(Classroom.id == classroom_id)
    result = await db.execute(stmt)
    classroom = result.scalar_one_or_none()
    if not classroom:
        raise api_error(404, "classroom_not_found", "Classroom not found")
    return classroom


@router.post("", response_model=ClassroomRead, status_code=201)
async def create_classroom(
    data: ClassroomCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    from app.db.models.classroom import parse_classroom_number

    existing = await db.execute(select(Classroom).where(Classroom.number == data.number))
    if existing.scalar_one_or_none():
        raise api_error(409, "classroom_already_exists", "Classroom with this number already exists")

    building, floor = parse_classroom_number(data.number)
    classroom = Classroom(
        number=data.number,
        building=building,
        floor=floor,
        capacity=data.capacity,
        room_type=data.room_type,
        equipment=data.equipment,
    )
    db.add(classroom)
    await db.commit()
    await db.refresh(classroom)
    return classroom


@router.patch("/{classroom_id}", response_model=ClassroomRead)
async def update_classroom(
    classroom_id: int,
    data: ClassroomUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    stmt = select(Classroom).where(Classroom.id == classroom_id)
    result = await db.execute(stmt)
    classroom = result.scalar_one_or_none()
    if not classroom:
        raise api_error(404, "classroom_not_found", "Classroom not found")

    if data.capacity is not None:
        classroom.capacity = data.capacity
    if data.room_type is not None:
        classroom.room_type = data.room_type
    if data.equipment is not None:
        classroom.equipment = data.equipment
    if data.needs_review is not None:
        classroom.needs_review = data.needs_review

    await db.commit()
    await db.refresh(classroom)
    return classroom


@router.delete("/{classroom_id}", status_code=204)
async def delete_classroom(
    classroom_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    stmt = select(Classroom).where(Classroom.id == classroom_id)
    result = await db.execute(stmt)
    classroom = result.scalar_one_or_none()
    if not classroom:
        raise api_error(404, "classroom_not_found", "Classroom not found")

    from app.db.models import LessonInstance, LessonTemplate, Booking
    li_check = await db.execute(
        select(LessonInstance).where(LessonInstance.classroom_id == classroom_id).limit(1)
    )
    if li_check.scalar_one_or_none():
        raise api_error(409, "classroom_has_related_lessons", "Classroom has related lessons")

    b_check = await db.execute(
        select(Booking).where(Booking.classroom_id == classroom_id).limit(1)
    )
    if b_check.scalar_one_or_none():
        raise api_error(409, "classroom_has_related_bookings", "Classroom has related bookings")

    await db.delete(classroom)
    await db.commit()
