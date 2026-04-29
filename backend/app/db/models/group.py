from __future__ import annotations
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Group(Base):
    __tablename__ = "group"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    student_count: Mapped[int] = mapped_column(Integer, nullable=False, default=25)

    template_links: Mapped[list["LessonTemplateGroup"]] = relationship(back_populates="group")

    def __repr__(self) -> str:
        return f"<Group {self.code}>"
