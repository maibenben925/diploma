from pydantic import BaseModel, Field


class GroupRead(BaseModel):
    id: int
    code: str
    student_count: int

    model_config = {"from_attributes": True}


class GroupUpdate(BaseModel):
    student_count: int
