from __future__ import annotations
import re
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def normalize_name(full_name: str) -> str:
    return re.sub(r"\s+", " ", full_name.strip()).lower()


class Teacher(Base):
    __tablename__ = "teacher"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_name: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)

    template_links: Mapped[list["LessonTemplateTeacher"]] = relationship(back_populates="teacher")

    def __init__(self, full_name: str, **kwargs):
        kwargs.setdefault("normalized_name", normalize_name(full_name))
        super().__init__(full_name=full_name, **kwargs)

    def __repr__(self) -> str:
        return f"<Teacher {self.full_name}>"
