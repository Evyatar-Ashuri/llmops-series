import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_message import ChatMessage
from app.models.chat_session import ChatSession
from app.domain.repositories.chat_session_repository import ChatSessionRepository


class SQLAlchemyChatSessionRepository(ChatSessionRepository):
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        user_id: uuid.UUID,
        title: str | None = None,
    ) -> ChatSession:
        session = ChatSession(
            user_id=user_id,
            title=title,
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def get_by_id(self, session_id: uuid.UUID) -> ChatSession | None:
        result = await self.db.execute(
            select(ChatSession).where(ChatSession.id == session_id)
        )
        return result.scalar_one_or_none()

    async def get_user_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ChatSession | None:
        result = await self.db.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_user_sessions(
        self,
        user_id: uuid.UUID,
    ) -> list[ChatSession]:
        result = await self.db.execute(
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_title(
        self,
        session_id: uuid.UUID,
        title: str,
    ) -> ChatSession | None:
        session = await self.get_by_id(session_id)
        if not session:
            return None

        session.title = title
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def delete_user_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> int:
        session = await self.get_user_session(session_id=session_id, user_id=user_id)
        if session is None:
            return 0

        message_count_result = await self.db.execute(
            select(func.count())
            .select_from(ChatMessage)
            .where(ChatMessage.session_id == session_id)
        )
        message_count = int(message_count_result.scalar_one())

        await self.db.execute(
            delete(ChatMessage).where(ChatMessage.session_id == session_id)
        )
        await self.db.delete(session)
        await self.db.commit()

        return message_count
