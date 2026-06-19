import json

from redis import Redis

from app.domain.repositories.session_repository import SessionRepository


class RedisSessionRepository(SessionRepository):
    def __init__(
        self,
        redis_client: Redis,
        ttl_seconds: int | None = 86400,
        key_prefix: str = "session",
    ) -> None:
        self.redis_client = redis_client
        self.ttl_seconds = ttl_seconds
        self.key_prefix = key_prefix

    def create(self, session_id: str) -> None:
        session_key = self._build_session_key(session_id)

        if not self.redis_client.exists(session_key):
            self.redis_client.set(session_key, "initialized")

        self._refresh_ttl(session_key)

    def exists(self, session_id: str) -> bool:
        session_key = self._build_session_key(session_id)
        return bool(self.redis_client.exists(session_key))

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        messages_key = self._build_messages_key(session_id)

        if not self.redis_client.exists(messages_key):
            return []

        items = self.redis_client.lrange(messages_key, 0, -1)
        self._refresh_ttl(messages_key)
        self._refresh_ttl(self._build_session_key(session_id))

        return [json.loads(item) for item in items]

    def set_history(self, session_id: str, messages: list[dict[str, str]]) -> None:
        if not messages:
            return

        session_key = self._build_session_key(session_id)
        messages_key = self._build_messages_key(session_id)

        if not self.redis_client.exists(session_key):
            self.redis_client.set(session_key, "initialized")

        self.redis_client.delete(messages_key)

        serialized_messages = [json.dumps(msg) for msg in messages]

        self.redis_client.rpush(messages_key, *serialized_messages)

        self._refresh_ttl(session_key)
        self._refresh_ttl(messages_key)

    def append_user_message(self, session_id: str, message: str) -> None:
        self._append_message(session_id, "user", message)

    def append_assistant_message(self, session_id: str, message: str) -> None:
        self._append_message(session_id, "assistant", message)

    def _append_message(self, session_id: str, role: str, content: str) -> None:
        session_key = self._build_session_key(session_id)
        messages_key = self._build_messages_key(session_id)

        if not self.redis_client.exists(session_key):
            raise ValueError(f"Session not found: {session_id}")

        payload = {"role": role, "content": content}
        self.redis_client.rpush(messages_key, json.dumps(payload))

        self._refresh_ttl(session_key)
        self._refresh_ttl(messages_key)

    def _build_session_key(self, session_id: str) -> str:
        return f"{self.key_prefix}:{session_id}:meta"

    def _build_messages_key(self, session_id: str) -> str:
        return f"{self.key_prefix}:{session_id}:messages"

    def _refresh_ttl(self, key: str) -> None:
        if self.ttl_seconds is not None:
            self.redis_client.expire(key, self.ttl_seconds)
