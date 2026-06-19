from app.auth.database import async_session_maker
from app.core.container.repositories import (
    get_session_repository,
    get_file_storage,
)
from app.repositories.sqlalchemy_chat_session_repository import (
    SQLAlchemyChatSessionRepository,
)
from app.services.ingestion_service import IngestionService


def build_ingestion_service_for_worker() -> IngestionService:
    db = async_session_maker()
    chat_session_repository = SQLAlchemyChatSessionRepository(db)

    return IngestionService(
        session_repository=get_session_repository(),
        chat_session_repository=chat_session_repository,
        file_storage=get_file_storage(),
    )
