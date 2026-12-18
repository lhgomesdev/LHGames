import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MemoryIn(BaseModel):
    content: str = Field(min_length=1, max_length=500, pattern=r"\S")


class MemoryOut(MemoryIn):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: str
    created_at: datetime
    updated_at: datetime
