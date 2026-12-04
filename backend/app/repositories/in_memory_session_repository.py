from app.domain.repositories.session_repository import SessionRepository


class InMemorySessionRepository(SessionRepository):
    def __init__(self) -> None:
        self._sessions: dict[str, list[dict[str, str]]] = {}
        self._ingestion_status: dict[str, str] = {}

    def create(self, session_id: str) -> None:
        self._sessions.setdefault(session_id, [])

    def exists(self, session_id: str) -> bool:
        return session_id in self._sessions

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        return list(self._sessions.get(session_id, []))

    def set_history(self, session_id: str, messages: list[dict[str, str]]) -> None:
        self._sessions[session_id] = list(messages)

    def append_user_message(self, session_id: str, message: str) -> None:
        self._ensure_session(session_id)
        self._sessions[session_id].append({"role": "user", "content": message})

    def append_assistant_message(self, session_id: str, message: str) -> None:
        self._ensure_session(session_id)
        self._sessions[session_id].append({"role": "assistant", "content": message})

    def set_ingestion_status(self, session_id: str, status: str) -> None:
        self._ingestion_status[session_id] = status

    def get_ingestion_status(self, session_id: str) -> str | None:
        return self._ingestion_status.get(session_id)

    def delete_session_data(self, session_id: str) -> int:
        deleted = 0
        if session_id in self._sessions:
            del self._sessions[session_id]
            deleted += 1
        if session_id in self._ingestion_status:
            del self._ingestion_status[session_id]
            deleted += 1
        return deleted

    def _ensure_session(self, session_id: str) -> None:
        if session_id not in self._sessions:
            raise ValueError(f"Session not found: {session_id}")
