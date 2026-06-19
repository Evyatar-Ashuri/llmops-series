import uuid
from typing import Protocol

from app.models.chat_session import ChatSession


class ChatSessionRepository(Protocol):
    async def create(
        self,
        user_id: uuid.UUID,
        title: str | None = None,
    ) -> ChatSession: ...

    async def get_by_id(self, session_id: uuid.UUID) -> ChatSession | None: ...

    async def get_user_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ChatSession | None: ...

    async def list_user_sessions(
        self,
        user_id: uuid.UUID,
    ) -> list[ChatSession]: ...
