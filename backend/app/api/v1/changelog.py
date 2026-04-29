from __future__ import annotations
from fastapi import APIRouter, Depends
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.db.models import ChangeLog
from app.schemas.changelog import ChangeLogRead

router = APIRouter(prefix="/changelog", tags=["changelog"])


@router.get("", response_model=list[ChangeLogRead])
async def list_changelog(
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    action: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    from app.services.changelog import get_changelog as get_changelog_svc
    entries = await get_changelog_svc(db, entity_type, entity_id, action, limit, offset)
    return entries
