import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SessionCreateResponse(BaseModel):
    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SessionSummary(BaseModel):
    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime
    ingestion_status: str = "idle"
    ready_for_chat: bool = False
    document_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class SessionListResponse(BaseModel):
    sessions: list[SessionSummary]


class ChatMessageRead(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SessionMessagesResponse(BaseModel):
    session_id: uuid.UUID
    messages: list[ChatMessageRead]


class SessionDocumentRead(BaseModel):
    file_key: str
    name: str


class SessionDocumentsResponse(BaseModel):
    session_id: uuid.UUID
    documents: list[SessionDocumentRead]


class SessionIngestionStatusResponse(BaseModel):
    session_id: uuid.UUID
    status: str = Field(
        description="One of: idle, processing, ready, failed",
    )
    ready_for_chat: bool
