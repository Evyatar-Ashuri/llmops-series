from app.auth.database import User
from app.domain.repositories.chat_session_repository import ChatSessionRepository


class SessionService:
    def __init__(self, session_repository: ChatSessionRepository) -> None:
        self.session_repository = session_repository

    async def create_session(self, user: User):
        return await self.session_repository.create(user_id=user.id)
