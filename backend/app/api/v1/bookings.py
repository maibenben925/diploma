from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.api.errors import api_error
from app.core.security import verify_admin_token
from app.db.models import Booking, BookingStatus
from app.schemas.booking import (
    BookingSuggestRequest, BookingSuggestResult,
    BookingCreate, BookingRead, BookingConflictError,
)
from app.schemas.recommendation import ApplyRecommendationsRequest
from app.services.bookings import (
    suggest_classrooms, create_booking, create_draft_booking_with_reschedule,
    confirm_draft_booking, delete_booking,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/suggest", response_model=list[BookingSuggestResult])
async def suggest_booking_classrooms(
    data: BookingSuggestRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    return await suggest_classrooms(
        db, data.date, data.pair_numbers,
        data.expected_capacity, data.required_room_type,
        data.required_equipment,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_booking_endpoint(
    data: BookingCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    result = await create_booking(db, data)
    if isinstance(result, BookingConflictError):
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=409,
            content={"error": result.model_dump()},
        )
    return BookingRead(
        id=result.id,
        classroom_id=result.classroom_id,
        date=result.date,
        pair_numbers=result.pair_numbers,
        title=result.title,
        description=result.description,
        organizer=result.organizer,
        expected_capacity=result.expected_capacity,
        required_room_type=result.required_room_type,
        status=result.status.value,
        created_at=result.created_at.isoformat(),
    )


@router.post("/with-reschedule")
async def create_booking_with_reschedule(
    data: BookingCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    result = await create_draft_booking_with_reschedule(db, data)
    draft = result["draft_booking"]
    recommendations = result["recommendations"]

    return {
        "draft_booking": {
            "id": draft.id,
            "classroom_id": draft.classroom_id,
            "date": str(draft.date),
            "pair_numbers": draft.pair_numbers,
            "title": draft.title,
            "status": draft.status.value,
        },
        "recommendations": recommendations,
    }


@router.post("/{draft_id}/confirm")
async def confirm_draft_booking_endpoint(
    draft_id: int,
    data: ApplyRecommendationsRequest,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    stmt = select(Booking).where(Booking.id == draft_id)
    result = await db.execute(stmt)
    booking = result.scalar_one_or_none()
    if not booking:
        raise api_error(404, "draft_booking_not_found", "Draft booking not found")

    assignments = [a.model_dump() for a in data.assignments]

    booking_result = await confirm_draft_booking(db, draft_id, assignments)
    if not booking_result:
        raise api_error(409, "confirm_failed", "Failed to confirm draft booking, possibly expired or conflict")
    return {"id": booking_result.id, "status": booking_result.status.value}


@router.delete("/{booking_id}", status_code=204)
async def delete_booking_endpoint(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token),
):
    success = await delete_booking(db, booking_id)
    if not success:
        raise api_error(404, "booking_not_found", "Booking not found")


@router.get("")
async def list_bookings(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Booking).order_by(Booking.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    bookings = list(result.scalars().all())

    return [
        BookingRead(
            id=b.id,
            classroom_id=b.classroom_id,
            date=b.date,
            pair_numbers=b.pair_numbers,
            title=b.title,
            description=b.description,
            organizer=b.organizer,
            expected_capacity=b.expected_capacity,
            required_room_type=b.required_room_type,
            status=b.status.value,
            created_at=b.created_at.isoformat(),
        )
        for b in bookings
    ]
