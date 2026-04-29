from __future__ import annotations
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import Group, Teacher, Discipline
from app.schemas.group import GroupRead, GroupUpdate
from app.schemas.teacher import TeacherRead
from app.schemas.discipline import DisciplineRead

router = APIRouter(tags=["directories"])


@router.get("/groups", response_model=list[GroupRead])
async def list_groups(
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Group).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.patch("/groups/{group_id}", response_model=GroupRead)
async def update_group(
    group_id: int,
    data: GroupUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    stmt = select(Group).where(Group.id == group_id)
    result = await db.execute(stmt)
    group = result.scalar_one_or_none()
    if not group:
        raise api_error(404, "group_not_found", "Group not found")
    group.student_count = data.student_count
    await db.commit()
    await db.refresh(group)
    return group


@router.get("/teachers", response_model=list[TeacherRead])
async def list_teachers(
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Teacher)
    if search:
        stmt = stmt.where(Teacher.normalized_name.ilike(f"%{search.lower()}%"))
    stmt = stmt.offset(offset).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/disciplines", response_model=list[DisciplineRead])
async def list_disciplines(
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Discipline).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())
