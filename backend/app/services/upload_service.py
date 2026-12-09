import re
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from app.domain.repositories.chat_session_repository import (
    ChatSessionRepository,
)
from app.domain.repositories.document_repository import (
    DocumentRepository,
)
from app.domain.repositories.file_storage import FileStorage
from app.domain.repositories.transaction_manager import (
    TransactionManager,
)
from app.utils.file_hash import calculate_file_hash
from app.utils.file_validation import validate_uploaded_files


class SessionNotFoundError(Exception):
    pass


@dataclass
class UploadResult:
    document_ids: list[UUID] = field(default_factory=list)
    file_keys: list[str] = field(default_factory=list)
    duplicates: list[str] = field(default_factory=list)


class UploadService:

    def __init__(
        self,
        chat_session_repository: ChatSessionRepository,
        document_repository: DocumentRepository,
        file_storage: FileStorage,
        transaction_manager: TransactionManager,
    ) -> None:
        self.chat_session_repository = chat_session_repository
        self.document_repository = document_repository
        self.file_storage = file_storage
        self.transaction_manager = transaction_manager

    @staticmethod
    def _get_safe_filename(filename: str) -> str:
        stem = Path(filename).stem
        suffix = Path(filename).suffix.lower()

        safe_stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", stem)

        return f"{safe_stem}{suffix}"

    async def _upload_files(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        files: list[UploadFile],
    ) -> UploadResult:

        session = await self.chat_session_repository.get_user_session(
            session_id=session_id,
            user_id=user_id,
        )

        if session is None:
            raise SessionNotFoundError("Session not found")

        validate_uploaded_files(files)

        result = UploadResult()

        for file in files:
            filename = file.filename
            file_size = file.size

            if filename is None or file_size is None:
                raise ValueError("Invalid file metadata")

            file_hash = await run_in_threadpool(
                calculate_file_hash,
                file.file,
            )

            safe_filename = self._get_safe_filename(filename)

            file_key = (
                f"{user_id}/{session_id}/"
                f"{uuid4().hex}_{safe_filename}"
            )

            document_id = (
                await self.document_repository.create_if_not_exists(
                    session_id=session_id,
                    filename=filename,
                    file_hash=file_hash,
                    file_key=file_key,
                    file_size=file_size,
                )
            )

            if document_id is None:
                result.duplicates.append(filename)
                continue

            await self.file_storage.upload_file(
                file.file,
                file_key,
            )

            result.document_ids.append(document_id)
            result.file_keys.append(file_key)

        return result

    async def upload_files(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        files: list[UploadFile],
    ) -> UploadResult:

        try:
            result = await self._upload_files(
                session_id=session_id,
                user_id=user_id,
                files=files,
            )

            await self.transaction_manager.commit()

            return result

        except Exception:
            await self.transaction_manager.rollback()
            raise
