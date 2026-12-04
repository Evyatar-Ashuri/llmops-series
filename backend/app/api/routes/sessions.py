from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.schemas.session import (
    ChatMessageRead,
    SessionCreateResponse,
    SessionDocumentsResponse,
    SessionDocumentRead,
    SessionIngestionStatusResponse,
    SessionListResponse,
    SessionMessagesResponse,
    SessionSummary,
)
from app.auth.service import current_active_user
from app.core.container import get_session_deletion_service, get_session_service
from app.core.logging import get_logger
from app.models.user import User
from app.services.session_deletion_exceptions import (
    SessionDeletionError,
    SessionForbiddenError,
    SessionNotFoundError,
)
from app.services.session_deletion_service import SessionDeletionService
from app.services.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])
logger = get_logger(__name__)


@router.post(
    "",
    response_model=SessionCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    user: User = Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    return await service.create_session(user)


@router.get("", response_model=SessionListResponse)
async def list_sessions(
    user: User = Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    summaries = await service.list_sessions(user)
    return SessionListResponse(
        sessions=[
            SessionSummary(
                id=item["session"].id,
                title=item["session"].title,
                created_at=item["session"].created_at,
                updated_at=item["session"].updated_at,
                ingestion_status=item["ingestion_status"],
                ready_for_chat=item["ready_for_chat"],
                document_count=item["document_count"],
            )
            for item in summaries
        ]
    )


@router.get("/{session_id}/messages", response_model=SessionMessagesResponse)
async def get_session_messages(
    session_id: UUID,
    user: User = Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    try:
        messages = await service.get_session_messages(
            user=user,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return SessionMessagesResponse(
        session_id=session_id,
        messages=[ChatMessageRead.model_validate(message) for message in messages],
    )


@router.get("/{session_id}/documents", response_model=SessionDocumentsResponse)
async def get_session_documents(
    session_id: UUID,
    user: User = Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    try:
        documents = await service.get_session_documents(
            user=user,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return SessionDocumentsResponse(
        session_id=session_id,
        documents=[SessionDocumentRead(**document) for document in documents],
    )


@router.get(
    "/{session_id}/ingestion-status",
    response_model=SessionIngestionStatusResponse,
)
async def get_ingestion_status(
    session_id: UUID,
    user: User = Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    try:
        payload = await service.get_ingestion_status(
            user=user,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return SessionIngestionStatusResponse(**payload)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: UUID,
    user: User = Depends(current_active_user),
    service: SessionDeletionService = Depends(get_session_deletion_service),
):
    try:
        deleted_counts = await service.delete_session(
            user=user,
            session_id=session_id,
        )
        logger.info(
            "Session deleted | session_id=%s user_id=%s counts=%s",
            session_id,
            user.id,
            deleted_counts,
        )
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Session not found") from exc
    except SessionForbiddenError as exc:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete this session",
        ) from exc
    except SessionDeletionError as exc:
        logger.error(
            "Session deletion failed | session_id=%s step=%s error=%s",
            session_id,
            exc.step,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete session during {exc.step} cleanup",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
