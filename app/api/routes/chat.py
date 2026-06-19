from fastapi import APIRouter, Depends

from app.api.schemas.chat import ChatRequest, ChatResponse
from app.auth.service import current_active_user
from app.core.container import get_chat_service
from app.models.user import User
from app.services.chat_service import ChatService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user: User = Depends(current_active_user),
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    return await service.handle_chat(request=request, user=user)
