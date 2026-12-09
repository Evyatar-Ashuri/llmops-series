from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from app.api.schemas.chat import UploadResponse
from app.auth.service import current_active_user
from app.core.container.repositories import (
    get_session_repository,
    get_task_queue,
)
from app.core.container.services import get_upload_service
from app.domain.repositories.task_queue import TaskQueue
from app.models.user import User
from app.services.ingestion_service import (
    INGESTION_STATUS_PROCESSING,
)
from app.services.upload_service import (
    SessionNotFoundError,
    UploadService,
)
from app.utils.file_validation import FileValidationError


router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload(
    session_id: UUID = Form(...),
    files: list[UploadFile] = File(...),
    user: User = Depends(current_active_user),
    upload_service: UploadService = Depends(get_upload_service),
    task_queue: TaskQueue = Depends(get_task_queue),
) -> UploadResponse:

    try:
        result = await upload_service.upload_files(
            session_id=session_id,
            user_id=user.id,
            files=files,
        )

    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except FileValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    if result.file_keys:
        get_session_repository().set_ingestion_status(
            str(session_id),
            INGESTION_STATUS_PROCESSING,
        )

        for document_id, file_key in zip(
            result.document_ids,
            result.file_keys,
            strict=True,
        ):
            task_queue.enqueue_ingestion_task(
                session_id=str(session_id),
                user_id=str(user.id),
                document_id=str(document_id),
                file_key=file_key,
            )

    return UploadResponse(
        message=(
            f"{len(result.file_keys)} files uploaded. "
            f"{len(result.duplicates)} duplicates skipped."
        ),
        session_id=session_id,
        file_keys=result.file_keys,
    )
