import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SessionCreateResponse(BaseModel):
    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
