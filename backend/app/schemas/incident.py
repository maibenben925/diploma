from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel, Field



class IncidentCreate(BaseModel):
    reason: str = Field(..., pattern="^(repair|emergency|event|other)$")
    description: str | None = None
    classroom_ids: list[int] = Field(..., min_length=1)
    starts_at: datetime
    ends_at: datetime


class IncidentRead(BaseModel):
    id: int
    reason: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    status: str
    created_at: datetime
    created_by: str
    classroom_ids: list[int] = Field(default_factory=list)
    affected_lesson_ids: list[int] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class IncidentPreview(BaseModel):
    affected_lessons: list[dict]
    classroom_ids: list[int]


class IncidentRecommendationsRequest(BaseModel):
    lesson_ids: list[int] | None = None


class IncidentApplyRequest(BaseModel):
    assignments: list[dict]
