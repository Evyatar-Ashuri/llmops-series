from langchain_core.messages import AIMessage, HumanMessage

from app.api.schemas.chat import ChatRequest, ChatResponse
from app.core.exceptions import DocumentPortalException
from app.domain.repositories.chat_session_repository import ChatSessionRepository
from app.domain.repositories.chat_message_repository import ChatMessageRepository
from app.domain.repositories.session_repository import SessionRepository
from app.domain.repositories.task_queue import TaskQueue
from app.models.user import User
from app.rag.document_chat.rag_engine import ConversationalRAG


class ChatService:
    def __init__(
        self,
        session_repository: SessionRepository,
        chat_session_repository: ChatSessionRepository,
        chat_message_repository: ChatMessageRepository,
        task_queue: TaskQueue,
    ) -> None:
        self.session_repository = session_repository
        self.chat_session_repository = chat_session_repository
        self.chat_message_repository = chat_message_repository
        self.task_queue = task_queue

    async def handle_chat(
        self,
        request: ChatRequest,
        user: User,
    ) -> ChatResponse:
        try:
            session_id = request.session_id
            message = request.message.strip()
            str_session_id = str(session_id)

            if not message:
                raise ValueError("Message cannot be empty")

            session = await self.chat_session_repository.get_user_session(
                session_id=session_id,
                user_id=user.id,
            )
            if not session:
                raise DocumentPortalException(f"Session not found: {session_id}")

            if not self.session_repository.exists(str_session_id):
                db_history = await self.chat_message_repository.list_by_session(
                    session_id
                )

                if db_history:
                    redis_payload = [
                        {"role": msg.role, "content": msg.content} for msg in db_history
                    ]

                    self.session_repository.set_history(str_session_id, redis_payload)

                else:
                    self.session_repository.create(str_session_id)

            history = self.session_repository.get_history(str_session_id)

            lc_history = []
            for msg in history:
                if msg["role"] == "user":
                    lc_history.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    lc_history.append(AIMessage(content=msg["content"]))

            rag = ConversationalRAG(session_id=str(session_id))
            rag.load_retriever()
            answer = rag.invoke(message, chat_history=lc_history)

            self.session_repository.append_user_message(str_session_id, message)
            self.session_repository.append_assistant_message(str_session_id, answer)

            self.task_queue.enqueue_persist_chat_messages(
                session_id=str_session_id,
                user_id=str(user.id),
                messages=[
                    {"role": "user", "content": message},
                    {"role": "assistant", "content": answer},
                ],
            )

            return ChatResponse(answer=answer)

        except Exception as exc:
            raise DocumentPortalException(f"Chat handling failed: {exc}") from exc
