import enum
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Text, Enum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


class EntityType(str, enum.Enum):
    lesson_instance = "lesson_instance"
    booking = "booking"
    incident = "incident"


class ActionType(str, enum.Enum):
    move = "move"
    cancel = "cancel"
    restore = "restore"
    split = "split"
    swap = "swap"
    create_booking = "create_booking"
    create_incident = "create_incident"
    resolve_incident = "resolve_incident"


class ChangeLog(Base):
    __tablename__ = "change_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    entity_type: Mapped[EntityType] = mapped_column(Enum(EntityType), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[ActionType] = mapped_column(Enum(ActionType), nullable=False)
    payload_before: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    payload_after: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<ChangeLog id={self.id} action={self.action}>"
