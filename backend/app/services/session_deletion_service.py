import uuid

from app.auth.database import User
from app.core.logging import get_logger
from app.domain.repositories.chat_session_repository import ChatSessionRepository
from app.domain.repositories.file_storage import FileStorage
from app.domain.repositories.session_repository import SessionRepository
from app.repositories.qdrant_repository import QdrantRepository
from app.services.session_deletion_exceptions import (
    SessionDeletionError,
    SessionForbiddenError,
    SessionNotFoundError,
)

logger = get_logger(__name__)


class SessionDeletionService:
    def __init__(
        self,
        chat_session_repository: ChatSessionRepository,
        session_repository: SessionRepository,
        file_storage: FileStorage,
        qdrant_repository: QdrantRepository,
    ) -> None:
        self.chat_session_repository = chat_session_repository
        self.session_repository = session_repository
        self.file_storage = file_storage
        self.qdrant_repository = qdrant_repository

    async def delete_session(
        self,
        *,
        user: User,
        session_id: uuid.UUID,
    ) -> dict[str, int]:
        session = await self.chat_session_repository.get_by_id(session_id)
        if session is None:
            raise SessionNotFoundError()

        if session.user_id != user.id:
            raise SessionForbiddenError()

        str_session_id = str(session_id)
        prefix = f"{user.id}/{session_id}/"
        deleted_counts = {
            "minio_objects": 0,
            "qdrant_vectors": 0,
            "redis_keys": 0,
            "postgres_messages": 0,
        }

        try:
            deleted_counts["minio_objects"] = await self.file_storage.delete_objects_by_prefix(
                prefix
            )
            logger.info(
                "Deleted MinIO objects | session_id=%s count=%s",
                str_session_id,
                deleted_counts["minio_objects"],
            )
        except Exception as exc:
            logger.error(
                "MinIO deletion failed | session_id=%s error=%s",
                str_session_id,
                exc,
                exc_info=True,
            )
            raise SessionDeletionError(
                "Failed to delete session documents from storage",
                step="minio",
            ) from exc

        try:
            deleted_counts["qdrant_vectors"] = (
                self.qdrant_repository.delete_by_session_id(str_session_id)
            )
        except Exception as exc:
            logger.error(
                "Qdrant deletion failed | session_id=%s error=%s",
                str_session_id,
                exc,
                exc_info=True,
            )
            raise SessionDeletionError(
                "Failed to delete session vectors",
                step="qdrant",
            ) from exc

        try:
            deleted_counts["redis_keys"] = self.session_repository.delete_session_data(
                str_session_id
            )
            logger.info(
                "Deleted Redis keys | session_id=%s count=%s",
                str_session_id,
                deleted_counts["redis_keys"],
            )
        except Exception as exc:
            logger.error(
                "Redis deletion failed | session_id=%s error=%s",
                str_session_id,
                exc,
                exc_info=True,
            )
            raise SessionDeletionError(
                "Failed to delete session cache data",
                step="redis",
            ) from exc

        try:
            deleted_counts["postgres_messages"] = (
                await self.chat_session_repository.delete_user_session(
                    session_id=session_id,
                    user_id=user.id,
                )
            )
            logger.info(
                "Deleted PostgreSQL session | session_id=%s messages=%s",
                str_session_id,
                deleted_counts["postgres_messages"],
            )
        except Exception as exc:
            logger.error(
                "PostgreSQL deletion failed | session_id=%s error=%s",
                str_session_id,
                exc,
                exc_info=True,
            )
            raise SessionDeletionError(
                "Failed to delete session database records",
                step="postgres",
            ) from exc

        return deleted_counts
