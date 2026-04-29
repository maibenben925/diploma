from __future__ import annotations
from pydantic import BaseModel, Field



class ClassroomCreate(BaseModel):
    number: str = Field(..., min_length=1, max_length=50)
    capacity: int | None = None
    room_type: str = Field(default="practice", pattern="^(lecture|practice|lab)$")
    equipment: list[str] = Field(default_factory=list)


class ClassroomUpdate(BaseModel):
    capacity: int | None = None
    room_type: str | None = Field(default=None, pattern="^(lecture|practice|lab)$")
    equipment: list[str] | None = None
    needs_review: bool | None = None


class ClassroomRead(BaseModel):
    id: int
    number: str
    building: str
    floor: int | None
    capacity: int | None
    room_type: str
    equipment: list[str] | None
    needs_review: bool

    model_config = {"from_attributes": True}
