from enum import Enum
from uuid import UUID
from typing import Annotated

from pydantic import BaseModel, Field


class ChatAnswer(BaseModel):
    answer: Annotated[str, Field(min_length=1, max_length=4096)]


class PromptType(str, Enum):
    CONTEXTUALIZE_QUESTION = "contextualize_question"
    CONTEXT_QA = "context_qa"


class UploadResponse(BaseModel):
    session_id: UUID
    message: str
    file_keys: list[str]
    status: str = "processing"


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    answer: str
