from __future__ import annotations
from datetime import date
from pydantic import BaseModel, Field



class BookingSuggestRequest(BaseModel):
    date: date
    pair_numbers: list[int] = Field(..., min_length=1)
    expected_capacity: int
    required_room_type: str | None = Field(default=None, pattern="^(lecture|practice|lab)$")
    required_equipment: list[str] = Field(default_factory=list)


class BookingSuggestResult(BaseModel):
    classroom_id: int
    number: str
    building: str
    floor: int | None
    capacity: int | None
    room_type: str
    total_cost: float
    short_reason: str


class BookingCreate(BaseModel):
    classroom_id: int | None = None
    date: date
    pair_numbers: list[int] = Field(..., min_length=1)
    title: str
    description: str | None = None
    organizer: str | None = None
    expected_capacity: int | None = None
    required_room_type: str | None = Field(default=None, pattern="^(lecture|practice|lab)$")


class BookingRead(BaseModel):
    id: int
    classroom_id: int | None
    date: date
    pair_numbers: list[int]
    title: str
    description: str | None
    organizer: str | None
    expected_capacity: int | None
    required_room_type: str | None
    status: str
    created_at: str

    model_config = {"from_attributes": True}


class BookingConflictDetail(BaseModel):
    pair_number: int
    lesson: dict | None = None


class BookingConflictError(BaseModel):
    code: str = "classroom_occupied"
    message: str = "Аудитория занята в указанных слотах"
    conflicts: list[BookingConflictDetail] = Field(default_factory=list)
