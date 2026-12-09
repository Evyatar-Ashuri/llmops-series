from functools import lru_cache

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.database import get_async_session
from app.core.container.infrastructure import redis_client, minio_client
from app.domain.repositories.task_queue import TaskQueue
from app.repositories.celery_task_queue import CeleryTaskQueue
from app.repositories.minio_storage import MinioFileStorage
from app.repositories.redis_session_repository import RedisSessionRepository
from app.repositories.sqlalchemy_chat_message_repository import (
    SQLAlchemyChatMessageRepository,
)
from app.repositories.sqlalchemy_chat_session_repository import (
    SQLAlchemyChatSessionRepository,
)

from app.repositories.sqlalchemy_document_repository import (
    SQLAlchemyDocumentRepository,
)

@lru_cache
def get_file_storage() -> MinioFileStorage:
    return MinioFileStorage(
        client=minio_client(),
        bucket_name="documents",
    )


@lru_cache
def get_session_repository() -> RedisSessionRepository:
    return RedisSessionRepository(redis_client=redis_client())


@lru_cache
def get_task_queue() -> TaskQueue:
    return CeleryTaskQueue()


def get_chat_session_repository(
    db: AsyncSession = Depends(get_async_session),
) -> SQLAlchemyChatSessionRepository:
    return SQLAlchemyChatSessionRepository(db)


def get_chat_message_repository(
    db: AsyncSession = Depends(get_async_session),
) -> SQLAlchemyChatMessageRepository:
    return SQLAlchemyChatMessageRepository(db)

def get_document_repository(
    db: AsyncSession = Depends(get_async_session),
) -> SQLAlchemyDocumentRepository:
    return SQLAlchemyDocumentRepository(db)
