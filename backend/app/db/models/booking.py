from __future__ import annotations
from datetime import date, datetime
from sqlalchemy import String, Integer, ForeignKey, Date, DateTime, Text, Enum, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.models.classroom import Classroom
import enum


class BookingStatus(str, enum.Enum):
    draft = "draft"
    confirmed = "confirmed"


class Booking(Base):
    __tablename__ = "booking"
    __table_args__ = (
        Index("ix_booking_classroom_date", "classroom_id", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classroom.id"), nullable=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    pair_numbers: Mapped[list[int]] = mapped_column(JSONB, nullable=False, default=list)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    organizer: Mapped[str | None] = mapped_column(String(200), nullable=True)
    expected_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_room_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[BookingStatus] = mapped_column(Enum(BookingStatus), nullable=False, default=BookingStatus.confirmed)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    classroom: Mapped["Classroom | None"] = relationship(back_populates="bookings")

    def __repr__(self) -> str:
        return f"<Booking id={self.id} title={self.title}>"
