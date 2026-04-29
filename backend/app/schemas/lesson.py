from __future__ import annotations
from datetime import date
from pydantic import BaseModel, Field



class LessonInstanceRead(BaseModel):
    id: int
    template_id: int
    date: date
    pair_number: int
    classroom_id: int | None
    secondary_classroom_id: int | None
    original_classroom_id: int | None
    status: str
    incident_id: int | None
    notes: str | None
    non_standard_time: bool
    has_conflict: bool

    model_config = {"from_attributes": True}


class LessonInstanceDetailRead(LessonInstanceRead):
    discipline: str | None = None
    lesson_type: str | None = None
    teachers: list[str] = Field(default_factory=list)
    groups: list[str] = Field(default_factory=list)
    classroom_number: str | None = None
    original_classroom_number: str | None = None


class LessonCancelRequest(BaseModel):
    mode: str = Field(default="cancel_only", pattern="^(cancel_only|cancel_and_mark_for_reschedule)$")


class LessonMoveRequest(BaseModel):
    classroom_id: int


class CancelByTeacherRequest(BaseModel):
    teacher_id: int
    date_from: date
    date_to: date
    comment: str = ""


class ReschedulePendingRequest(BaseModel):
    lesson_ids: list[int] | None = None
