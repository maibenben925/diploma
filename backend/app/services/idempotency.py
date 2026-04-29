from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import IdempotencyRecord


async def get_record(
    session: AsyncSession,
    key: str,
    endpoint: str,
) -> IdempotencyRecord | None:
    stmt = select(IdempotencyRecord).where(
        IdempotencyRecord.key == key,
        IdempotencyRecord.endpoint == endpoint,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def save_record(
    session: AsyncSession,
    key: str,
    endpoint: str,
    response_payload: dict,
    status_code: int = 200,
) -> IdempotencyRecord:
    record = IdempotencyRecord(
        key=key,
        endpoint=endpoint,
        response_payload=response_payload,
        status_code=status_code,
    )
    session.add(record)
    await session.flush()
    return record

