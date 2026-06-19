import asyncio
from uuid import UUID

from celery.utils.log import get_task_logger

from app.repositories.sqlalchemy_chat_message_repository import (
    SQLAlchemyChatMessageRepository,
)
from app.worker.celery_app import celery_app
from app.worker.db import AsyncSessionLocal

logger = get_task_logger(__name__)


async def _persist_chat_messages_async(
    *,
    session_id: str,
    user_id: str,
    messages: list[dict[str, str]],
) -> None:
    async with AsyncSessionLocal() as db:
        repository = SQLAlchemyChatMessageRepository(db=db)
        await repository.save_many(
            session_id=UUID(session_id),
            user_id=UUID(user_id),
            messages=messages,
        )


@celery_app.task(
    bind=True,
    name="persist_chat_messages",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=900,
    retry_jitter=True,
    max_retries=5,
)
def persist_chat_messages(
    self,
    *,
    session_id: str,
    user_id: str,
    messages: list[dict[str, str]],
) -> None:
    logger.info(
        "Persisting chat messages",
        extra={
            "session_id": session_id,
            "user_id": user_id,
            "message_count": len(messages),
        },
    )

    asyncio.run(
        _persist_chat_messages_async(
            session_id=session_id,
            user_id=user_id,
            messages=messages,
        )
    )
