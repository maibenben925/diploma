from __future__ import annotations
from pydantic import BaseModel



class DisciplineRead(BaseModel):
    id: int
    name: str
    required_equipment: list[str] | None

    model_config = {"from_attributes": True}
