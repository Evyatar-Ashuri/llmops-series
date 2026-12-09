from fastapi import Depends

from app.core.container.repositories import (
    get_chat_message_repository,
    get_chat_session_repository,
    get_document_repository,
    get_file_storage,
    get_session_repository,
    get_task_queue,
)
from app.domain.repositories.file_storage import FileStorage
from app.repositories.sqlalchemy_chat_message_repository import (
    SQLAlchemyChatMessageRepository,
)
from app.repositories.sqlalchemy_chat_session_repository import (
    SQLAlchemyChatSessionRepository,
)
from app.services.chat_service import ChatService
from app.services.ingestion_service import IngestionService
from app.services.session_deletion_service import SessionDeletionService
from app.services.session_service import SessionService
from app.repositories.qdrant_repository import qdrant_repository

from app.domain.repositories.document_repository import (
    DocumentRepository,
)
from app.domain.repositories.chat_session_repository import (
    ChatSessionRepository,
)
from app.services.upload_service import UploadService
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.database import get_async_session

def get_chat_service(
    chat_session_repository: SQLAlchemyChatSessionRepository = Depends(
        get_chat_session_repository
    ),
    chat_message_repository: SQLAlchemyChatMessageRepository = Depends(
        get_chat_message_repository
    ),
) -> ChatService:
    return ChatService(
        session_repository=get_session_repository(),
        chat_session_repository=chat_session_repository,
        chat_message_repository=chat_message_repository,
        task_queue=get_task_queue(),
    )


def get_ingestion_service(
    chat_session_repository: SQLAlchemyChatSessionRepository = Depends(
        get_chat_session_repository
    ),
    file_storage: FileStorage = Depends(get_file_storage),
) -> IngestionService:
    return IngestionService(
        session_repository=get_session_repository(),
        chat_session_repository=chat_session_repository,
        file_storage=file_storage,
    )


def get_session_service(
    chat_session_repository: SQLAlchemyChatSessionRepository = Depends(
        get_chat_session_repository
    ),
    chat_message_repository: SQLAlchemyChatMessageRepository = Depends(
        get_chat_message_repository
    ),
    file_storage: FileStorage = Depends(get_file_storage),
) -> SessionService:
    return SessionService(
        chat_session_repository=chat_session_repository,
        chat_message_repository=chat_message_repository,
        session_repository=get_session_repository(),
        file_storage=file_storage,
    )


def get_session_deletion_service(
    chat_session_repository: SQLAlchemyChatSessionRepository = Depends(
        get_chat_session_repository
    ),
    file_storage: FileStorage = Depends(get_file_storage),
) -> SessionDeletionService:
    return SessionDeletionService(
        chat_session_repository=chat_session_repository,
        session_repository=get_session_repository(),
        file_storage=file_storage,
        qdrant_repository=qdrant_repository,
    )

def get_upload_service(
    chat_session_repository: ChatSessionRepository = Depends(
        get_chat_session_repository
    ),
    document_repository: DocumentRepository = Depends(
        get_document_repository
    ),
    file_storage: FileStorage = Depends(get_file_storage),
    db: AsyncSession = Depends(get_async_session),
) -> UploadService:
    return UploadService(
        chat_session_repository=chat_session_repository,
        document_repository=document_repository,
        file_storage=file_storage,
        transaction_manager=db,
    )
