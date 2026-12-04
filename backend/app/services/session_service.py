import uuid

from app.auth.database import User
from app.domain.repositories.chat_message_repository import ChatMessageRepository
from app.domain.repositories.chat_session_repository import ChatSessionRepository
from app.domain.repositories.file_storage import FileStorage
from app.domain.repositories.session_repository import SessionRepository
from app.models.chat_session import ChatSession
from app.services.ingestion_service import INGESTION_STATUS_READY
from app.services.session_titles import format_chat_title, next_chat_number, parse_chat_number


class SessionService:
    def __init__(
        self,
        chat_session_repository: ChatSessionRepository,
        chat_message_repository: ChatMessageRepository,
        session_repository: SessionRepository,
        file_storage: FileStorage,
    ) -> None:
        self.chat_session_repository = chat_session_repository
        self.chat_message_repository = chat_message_repository
        self.session_repository = session_repository
        self.file_storage = file_storage

    async def create_session(self, user: User) -> ChatSession:
        await self._ensure_session_titles(user)
        sessions = await self.chat_session_repository.list_user_sessions(user.id)
        title = format_chat_title(
            next_chat_number([session.title for session in sessions])
        )
        return await self.chat_session_repository.create(
            user_id=user.id,
            title=title,
        )

    async def list_sessions(self, user: User):
        await self._ensure_session_titles(user)
        sessions = await self.chat_session_repository.list_user_sessions(user.id)
        summaries = []

        for session in sessions:
            str_session_id = str(session.id)
            ingestion_status = (
                self.session_repository.get_ingestion_status(str_session_id) or "idle"
            )
            ready_for_chat = ingestion_status == INGESTION_STATUS_READY or (
                self.session_repository.exists(str_session_id)
            )
            prefix = f"{user.id}/{session.id}/"
            document_count = len(await self.file_storage.list_objects(prefix))

            summaries.append(
                {
                    "session": session,
                    "ingestion_status": ingestion_status,
                    "ready_for_chat": ready_for_chat,
                    "document_count": document_count,
                }
            )

        return summaries

    async def get_session_messages(
        self,
        *,
        user: User,
        session_id: uuid.UUID,
    ):
        session = await self.chat_session_repository.get_user_session(
            session_id=session_id,
            user_id=user.id,
        )
        if not session:
            raise ValueError("Session not found for this user")

        return await self.chat_message_repository.list_by_session(
            session_id=session_id,
            limit=100,
        )

    async def get_session_documents(
        self,
        *,
        user: User,
        session_id: uuid.UUID,
    ) -> list[dict[str, str]]:
        session = await self.chat_session_repository.get_user_session(
            session_id=session_id,
            user_id=user.id,
        )
        if not session:
            raise ValueError("Session not found for this user")

        prefix = f"{user.id}/{session_id}/"
        object_names = await self.file_storage.list_objects(prefix)

        documents = []
        for object_name in object_names:
            documents.append(
                {
                    "file_key": object_name,
                    "name": object_name.split("/")[-1],
                }
            )

        return documents

    async def get_ingestion_status(
        self,
        *,
        user: User,
        session_id: uuid.UUID,
    ) -> dict[str, object]:
        session = await self.chat_session_repository.get_user_session(
            session_id=session_id,
            user_id=user.id,
        )
        if not session:
            raise ValueError("Session not found for this user")

        str_session_id = str(session_id)
        status = self.session_repository.get_ingestion_status(str_session_id) or "idle"
        ready_for_chat = status == INGESTION_STATUS_READY or self.session_repository.exists(
            str_session_id
        )

        return {
            "session_id": session_id,
            "status": status,
            "ready_for_chat": ready_for_chat,
        }

    async def _ensure_session_titles(self, user: User) -> None:
        sessions = await self.chat_session_repository.list_user_sessions(user.id)
        untitled = sorted(
            (
                session
                for session in sessions
                if not session.title or not session.title.strip()
            ),
            key=lambda session: session.created_at,
        )

        if not untitled:
            return

        used_numbers = {
            number
            for session in sessions
            if (number := parse_chat_number(session.title)) is not None
        }

        next_number = 1
        for session in untitled:
            while next_number in used_numbers:
                next_number += 1

            await self.chat_session_repository.update_title(
                session_id=session.id,
                title=format_chat_title(next_number),
            )
            used_numbers.add(next_number)
            next_number += 1
