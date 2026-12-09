import tempfile
from pathlib import Path
from uuid import UUID, uuid4

from app.core.exceptions import DocumentPortalException
from app.domain.repositories.chat_session_repository import ChatSessionRepository
from app.domain.repositories.file_storage import FileStorage
from app.domain.repositories.session_repository import SessionRepository
from app.rag.document_ingestion.ingestor import ChatIngestor

INGESTION_STATUS_PROCESSING = "processing"
INGESTION_STATUS_READY = "ready"
INGESTION_STATUS_FAILED = "failed"


class IngestionService:
    def __init__(
        self,
        session_repository: SessionRepository,
        chat_session_repository: ChatSessionRepository,
        file_storage: FileStorage,
    ) -> None:
        self.session_repository = session_repository
        self.chat_session_repository = chat_session_repository
        self.file_storage = file_storage

    async def process_stored_files(
        self,
        session_id: UUID,
        user_id: UUID,
        file_keys: list[str],
        document_id: UUID,
    ) -> None:
        str_session_id = str(session_id)

        try:
            if len(file_keys) != 1:
                raise ValueError("Expected exactly one file per document")

            session = await self.chat_session_repository.get_user_session(
                session_id=session_id,
                user_id=user_id,
            )
            if not session:
                raise ValueError("Session not found for this user")

            self.session_repository.set_ingestion_status(
                str_session_id,
                INGESTION_STATUS_PROCESSING,
            )

            ingestor = ChatIngestor(session_id=str_session_id)

            with tempfile.TemporaryDirectory(prefix="ingest_") as temp_dir:
                workspace = Path(temp_dir)
                downloaded_paths: list[Path] = []

                for file_key in file_keys:
                    original_name = Path(file_key).name
                    ext = Path(original_name).suffix.lower()
                    safe_stem = Path(original_name).stem.replace(" ", "_")
                    local_name = f"{safe_stem}_{uuid4().hex[:8]}{ext}"
                    destination_path = workspace / local_name

                    await self.file_storage.download_file(
                        object_name=file_key,
                        destination_path=destination_path,
                    )
                    downloaded_paths.append(destination_path)

                ingestor.build_retriever_from_paths(
                    paths=downloaded_paths,
                    document_id=document_id,
                    search_type="mmr",
                    fetch_k=20,
                    lambda_mult=0.5,
                )

            self.session_repository.create(str_session_id)
            self.session_repository.set_ingestion_status(
                str_session_id,
                INGESTION_STATUS_READY,
            )

        except Exception as exc:
            self.session_repository.set_ingestion_status(
                str_session_id,
                INGESTION_STATUS_FAILED,
            )
            raise DocumentPortalException(
                f"Stored file ingestion failed: {exc}"
            ) from exc
