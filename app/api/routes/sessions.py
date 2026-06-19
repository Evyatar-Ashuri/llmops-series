from fastapi import APIRouter, Depends, status

from app.api.schemas.session import SessionCreateResponse
from app.auth.service import current_active_user
from app.core.container import get_session_service
from app.services.session_service import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post(
    "",
    response_model=SessionCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session(
    user=Depends(current_active_user),
    service: SessionService = Depends(get_session_service),
):
    return await service.create_session(user)
