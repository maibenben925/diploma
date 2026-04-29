from __future__ import annotations
from pydantic import BaseModel, Field



class CostBreakdownItem(BaseModel):
    factor: str
    value: float
    comment: str


class AlternativeAssignment(BaseModel):
    classroom_id: int
    total_cost: float
    short_reason: str


class RecommendationResult(BaseModel):
    lesson_id: int
    assignment_type: str = "direct"
    suggested_classroom_id: int | None = None
    secondary_classroom_id: int | None = None
    swap_with_lesson_id: int | None = None
    total_cost: float = 0.0
    breakdown: list[CostBreakdownItem] = Field(default_factory=list)
    alternatives: list[AlternativeAssignment] = Field(default_factory=list)


class RecommendationRequest(BaseModel):
    lesson_ids: list[int] = Field(..., min_length=1)


class ApplyRecommendationItem(BaseModel):
    lesson_id: int
    classroom_id: int | None = None
    secondary_classroom_id: int | None = None
    assignment_type: str = "direct"
    swap_with_lesson_id: int | None = None
    swap_target_classroom_id: int | None = None


class ApplyRecommendationsRequest(BaseModel):
    assignments: list[ApplyRecommendationItem]
    idempotency_key: str | None = None
