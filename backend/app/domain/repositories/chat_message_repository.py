from typing import Protocol
from uuid import UUID

from app.models.chat_message import ChatMessage


class ChatMessageRepository(Protocol):
    async def save_many(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        messages: list[dict[str, str]],
    ) -> list[ChatMessage]: ...

    async def list_by_session(
        self,
        session_id: UUID,
        limit: int = 20,
    ) -> list[ChatMessage]: ...
