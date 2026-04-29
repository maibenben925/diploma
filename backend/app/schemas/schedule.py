from __future__ import annotations
from datetime import date
from pydantic import BaseModel



class PairSlot(BaseModel):
    number: int
    start: str
    end: str


class ClassroomInfo(BaseModel):
    id: int
    number: str
    capacity: int | None
    building: str
    floor: int | None


class CellLesson(BaseModel):
    id: int
    discipline: str | None
    lesson_type: str | None
    teachers: list[str]
    groups: list[str]
    status: str
    was_moved: bool


class Cell(BaseModel):
    classroom_id: int
    pair_number: int
    lesson: CellLesson | None = None
    incident: dict | None = None
    booking: dict | None = None


class DayInfo(BaseModel):
    date: date
    day_of_week: int
    cells: list[Cell]


class ScheduleGridResponse(BaseModel):
    date_from: date
    date_to: date
    pair_slots: list[PairSlot]
    classrooms: list[ClassroomInfo]
    days: list[DayInfo]
