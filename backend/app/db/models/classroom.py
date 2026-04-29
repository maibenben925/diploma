from __future__ import annotations
import re

from sqlalchemy import String, Integer, Boolean, Text, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.config import settings
from app.db.base import Base


def parse_classroom_number(number: str) -> tuple[str, int | None]:
    m = re.match(r"^([А-ЯA-Z])-([0-9]+)$", number)
    if not m:
        return number[0] if number else "", None
    building = m.group(1)
    room_digits = m.group(2)
    floor_digit_count = settings.BUILDING_FLOOR_DIGITS.get(building, 1)
    floor_str = room_digits[:floor_digit_count]
    try:
        floor = int(floor_str)
    except ValueError:
        floor = None
    return building, floor


class Classroom(Base):
    __tablename__ = "classroom"
    __table_args__ = (
        Index("ix_classroom_building", "building"),
        Index("ix_classroom_floor", "floor"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    building: Mapped[str] = mapped_column(String(10), nullable=False)
    floor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    room_type: Mapped[str] = mapped_column(String(20), nullable=False, default="practice")
    equipment: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True, default=list)
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    lesson_templates: Mapped[list["LessonTemplate"]] = relationship(back_populates="classroom")
    lesson_instances: Mapped[list["LessonInstance"]] = relationship(back_populates="classroom", foreign_keys="LessonInstance.classroom_id")
    incident_links: Mapped[list["IncidentClassroom"]] = relationship(back_populates="classroom")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="classroom")

    def __init__(self, number: str, **kwargs):
        building, floor = parse_classroom_number(number)
        kwargs.setdefault("building", building)
        kwargs.setdefault("floor", floor)
        super().__init__(number=number, **kwargs)

    def __repr__(self) -> str:
        return f"<Classroom {self.number}>"
