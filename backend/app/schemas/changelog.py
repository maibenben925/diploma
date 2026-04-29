from __future__ import annotations
from datetime import datetime
from pydantic import BaseModel



class ChangeLogRead(BaseModel):
    id: int
    created_at: datetime
    entity_type: str
    entity_id: int
    action: str
    payload_before: dict | None
    payload_after: dict | None
    comment: str | None

    model_config = {"from_attributes": True}
