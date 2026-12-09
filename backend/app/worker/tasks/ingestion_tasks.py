import asyncio
from uuid import UUID

from app.worker.db import AsyncSessionLocal
from app.core.container.repositories import (
    get_file_storage,
    get_session_repository,
)
from app.repositories.sqlalchemy_chat_session_repository import (
    SQLAlchemyChatSessionRepository,
)
from app.repositories.sqlalchemy_document_repository import (
    SQLAlchemyDocumentRepository,
)
from app.services.ingestion_service import IngestionService
from app.worker.celery_app import celery_app


@celery_app.task(
    name="ingest_document_task",
    bind=True,
    max_retries=3,
)
def ingest_document_task(
    self,
    session_id: str,
    user_id: str,
    document_id: str,
    file_key: str,
):
    async def run() -> None:
        async with AsyncSessionLocal() as db:
            document_repository = SQLAlchemyDocumentRepository(db)
            chat_session_repository = SQLAlchemyChatSessionRepository(db)

            doc_id = UUID(document_id)

            session = await chat_session_repository.get_user_session(
                session_id=UUID(session_id),
                user_id=UUID(user_id),
            )

            if session is None:
                raise ValueError("Session not found for this user")

            status = await document_repository.get_status(doc_id)

            if status is None:
                raise ValueError("Document not found")

            if status in ("ready", "failed"):
                return

            await document_repository.update_status(
                doc_id,
                "processing",
            )
            await db.commit()

            service = IngestionService(
                session_repository=get_session_repository(),
                chat_session_repository=chat_session_repository,
                file_storage=get_file_storage(),
            )

            try:
                await service.process_stored_files(
                    session_id=UUID(session_id),
                    user_id=UUID(user_id),
                    file_keys=[file_key],
                    document_id=doc_id,
                )

                await document_repository.update_status(
                    doc_id,
                    "ready",
                )
                await db.commit()

            except Exception:
                await db.rollback()

                status = (
                    "failed"
                    if self.request.retries >= self.max_retries
                    else "pending"
                )

                await document_repository.update_status(
                    doc_id,
                    status,
                )
                await db.commit()

                raise

    try:
        asyncio.run(run())

    except Exception as exc:
        raise self.retry(exc=exc, countdown=5)
