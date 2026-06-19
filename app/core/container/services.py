from fastapi import Depends

from app.core.container.repositories import (
    get_chat_message_repository,
    get_chat_session_repository,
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
from app.services.session_service import SessionService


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
) -> SessionService:
    return SessionService(session_repository=chat_session_repository)
