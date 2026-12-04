import re
import uuid
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException

from app.api.schemas.chat import UploadResponse
from app.auth.service import current_active_user
from app.core.container.repositories import get_file_storage, get_session_repository, get_task_queue
from app.models.user import User
from app.domain.repositories.file_storage import FileStorage
from app.domain.repositories.task_queue import TaskQueue
from app.services.ingestion_service import INGESTION_STATUS_PROCESSING

router = APIRouter(tags=["upload"])

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".pptx",
    ".md",
    ".csv",
    ".xlsx",
    ".xls",
}
MAX_FILE_SIZE = 25 * 1024 * 1024


def get_safe_filename(filename: str) -> str:
    stem = Path(filename).stem
    suffix = Path(filename).suffix.lower()
    safe_stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", stem)
    return f"{safe_stem}{suffix}"


@router.post("/upload", response_model=UploadResponse)
async def upload(
    session_id: UUID = Form(...),
    files: list[UploadFile] = File(...),
    user: User = Depends(current_active_user),
    storage: FileStorage = Depends(get_file_storage),
    task_queue: TaskQueue = Depends(get_task_queue),
) -> UploadResponse:
    uploaded_keys = []

    for file in files:
        ext = Path(file.filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=400, detail=f"File type {ext} is not supported"
            )

        if file.size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File {file.filename} exceeds maximum size of 25MB",
            )

        safe_name = get_safe_filename(file.filename)
        unique_id = uuid.uuid4().hex[:6]
        file_key = f"{user.id}/{session_id}/{unique_id}_{safe_name}"

        await storage.upload_file(file.file, file_key)
        uploaded_keys.append(file_key)

    get_session_repository().set_ingestion_status(
        str(session_id),
        INGESTION_STATUS_PROCESSING,
    )

    task_queue.enqueue_ingestion_task(
        session_id=str(session_id),
        user_id=str(user.id),
        file_keys=uploaded_keys,
    )

    return UploadResponse(
        message="Files uploaded successfully. Processing started in background.",
        session_id=session_id,
        file_keys=uploaded_keys,
    )
