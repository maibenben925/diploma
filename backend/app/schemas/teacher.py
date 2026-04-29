from pydantic import BaseModel


class TeacherRead(BaseModel):
    id: int
    full_name: str
    normalized_name: str | None

    model_config = {"from_attributes": True}
