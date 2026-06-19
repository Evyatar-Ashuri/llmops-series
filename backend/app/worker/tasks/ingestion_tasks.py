import asyncio
from uuid import UUID

from app.auth.database import async_session_maker
from app.core.container.repositories import get_file_storage, get_session_repository
from app.repositories.sqlalchemy_chat_session_repository import (
    SQLAlchemyChatSessionRepository,
)
from app.services.ingestion_service import IngestionService
from app.worker.celery_app import celery_app


@celery_app.task(name="ingest_document_task", bind=True, max_retries=3)
def ingest_document_task(self, session_id: str, user_id: str, file_keys: list[str]):
    try:

        async def run():
            async with async_session_maker() as db:
                chat_session_repository = SQLAlchemyChatSessionRepository(db)

                service = IngestionService(
                    session_repository=get_session_repository(),
                    chat_session_repository=chat_session_repository,
                    file_storage=get_file_storage(),
                )

                await service.process_stored_files(
                    session_id=UUID(session_id),
                    user_id=UUID(user_id),
                    file_keys=file_keys,
                )

        asyncio.run(run())

    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)
