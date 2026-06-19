import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_message import ChatMessage
from app.domain.repositories.chat_message_repository import ChatMessageRepository


class SQLAlchemyChatMessageRepository(ChatMessageRepository):
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save_many(
        self,
        *,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        messages: list[dict[str, str]],
    ) -> list[ChatMessage]:
        rows: list[ChatMessage] = []

        for message in messages:
            row = ChatMessage(
                session_id=session_id,
                user_id=user_id,
                role=message["role"],
                content=message["content"],
            )
            rows.append(row)

        self.db.add_all(rows)
        await self.db.commit()

        for row in rows:
            await self.db.refresh(row)

        return rows

    async def list_by_session(
        self,
        session_id: uuid.UUID,
        limit: int = 20,
    ) -> list[ChatMessage]:
        result = await self.db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(limit)
        )
        messages = list(result.scalars().all())
        messages.reverse()
        return messages
