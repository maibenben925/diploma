from __future__ import annotations
import enum
from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, Enum, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class IncidentReason(str, enum.Enum):
    repair = "repair"
    emergency = "emergency"
    event = "event"
    other = "other"


class IncidentStatus(str, enum.Enum):
    active = "active"
    resolved = "resolved"
    cancelled = "cancelled"


class Incident(Base):
    __tablename__ = "incident"
    __table_args__ = (
        Index("ix_incident_status", "status"),
        Index("ix_incident_starts_ends", "starts_at", "ends_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reason: Mapped[IncidentReason] = mapped_column(Enum(IncidentReason), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[IncidentStatus] = mapped_column(Enum(IncidentStatus), nullable=False, default=IncidentStatus.active)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    created_by: Mapped[str] = mapped_column(String(100), nullable=False, default="system")

    classroom_links: Mapped[list["IncidentClassroom"]] = relationship(back_populates="incident", cascade="all, delete-orphan")
    affected_lessons: Mapped[list["LessonInstance"]] = relationship(back_populates="incident")

    def __repr__(self) -> str:
        return f"<Incident id={self.id} reason={self.reason}>"


class IncidentClassroom(Base):
    __tablename__ = "incident_classrooms"

    incident_id: Mapped[int] = mapped_column(ForeignKey("incident.id", ondelete="CASCADE"), primary_key=True)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classroom.id"), primary_key=True)

    incident: Mapped["Incident"] = relationship(back_populates="classroom_links")
    classroom: Mapped["Classroom"] = relationship(back_populates="incident_links")
