from __future__ import annotations
import enum
from datetime import date, datetime
from sqlalchemy import String, Integer, ForeignKey, Enum, Date, DateTime, Text, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class LessonType(str, enum.Enum):
    lecture = "lecture"
    practice = "practice"
    lab = "lab"


class LessonStatus(str, enum.Enum):
    scheduled = "scheduled"
    cancelled = "cancelled"
    moved = "moved"
    awaiting_reschedule = "awaiting_reschedule"


class LessonTemplate(Base):
    __tablename__ = "lesson_template"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uid: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    discipline_id: Mapped[int] = mapped_column(ForeignKey("discipline.id"), nullable=False)
    classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classroom.id"), nullable=True)
    pair_number: Mapped[int] = mapped_column(Integer, nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    rrule: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    lesson_type: Mapped[LessonType] = mapped_column(Enum(LessonType), nullable=False, default=LessonType.practice)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    discipline: Mapped["Discipline"] = relationship(back_populates="lesson_templates")
    classroom: Mapped["Classroom | None"] = relationship(back_populates="lesson_templates")
    teacher_links: Mapped[list["LessonTemplateTeacher"]] = relationship(back_populates="template", cascade="all, delete-orphan")
    group_links: Mapped[list["LessonTemplateGroup"]] = relationship(back_populates="template", cascade="all, delete-orphan")
    instances: Mapped[list["LessonInstance"]] = relationship(back_populates="template")

    def __repr__(self) -> str:
        return f"<LessonTemplate uid={self.uid}>"


class LessonTemplateTeacher(Base):
    __tablename__ = "lesson_template_teachers"

    template_id: Mapped[int] = mapped_column(ForeignKey("lesson_template.id", ondelete="CASCADE"), primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teacher.id"), primary_key=True)

    template: Mapped["LessonTemplate"] = relationship(back_populates="teacher_links")
    teacher: Mapped["Teacher"] = relationship(back_populates="template_links")


class LessonTemplateGroup(Base):
    __tablename__ = "lesson_template_groups"

    template_id: Mapped[int] = mapped_column(ForeignKey("lesson_template.id", ondelete="CASCADE"), primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("group.id"), primary_key=True)

    template: Mapped["LessonTemplate"] = relationship(back_populates="group_links")
    group: Mapped["Group"] = relationship(back_populates="template_links")


class LessonInstance(Base):
    __tablename__ = "lesson_instance"
    __table_args__ = (
        UniqueConstraint("template_id", "date", name="uq_lesson_instance_template_date"),
        Index("ix_lesson_instance_date_pair", "date", "pair_number"),
        Index("ix_lesson_instance_classroom_date_pair", "classroom_id", "date", "pair_number"),
        Index("ix_lesson_instance_status", "status"),
        Index("ix_lesson_instance_template_id", "template_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("lesson_template.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    pair_number: Mapped[int] = mapped_column(Integer, nullable=False)
    classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classroom.id"), nullable=True)
    secondary_classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classroom.id"), nullable=True)
    original_classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classroom.id"), nullable=True)
    status: Mapped[LessonStatus] = mapped_column(Enum(LessonStatus), nullable=False, default=LessonStatus.scheduled)
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incident.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    non_standard_time: Mapped[bool] = mapped_column(default=False)
    has_conflict: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    template: Mapped["LessonTemplate"] = relationship(back_populates="instances")
    classroom: Mapped["Classroom | None"] = relationship(foreign_keys=[classroom_id], back_populates="lesson_instances")
    secondary_classroom: Mapped["Classroom | None"] = relationship(foreign_keys=[secondary_classroom_id])
    original_classroom: Mapped["Classroom | None"] = relationship(foreign_keys=[original_classroom_id])
    incident: Mapped["Incident | None"] = relationship(back_populates="affected_lessons")

    def __repr__(self) -> str:
        return f"<LessonInstance id={self.id} date={self.date} pair={self.pair_number}>"
