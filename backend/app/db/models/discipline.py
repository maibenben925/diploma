from __future__ import annotations
from sqlalchemy import String, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Discipline(Base):
    __tablename__ = "discipline"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    required_equipment: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True, default=list)

    lesson_templates: Mapped[list["LessonTemplate"]] = relationship(back_populates="discipline")

    def __repr__(self) -> str:
        return f"<Discipline {self.name}>"
