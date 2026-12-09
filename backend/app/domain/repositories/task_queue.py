from typing import Protocol


class TaskQueue(Protocol):
    def enqueue_persist_chat_messages(
        self,
        *,
        session_id: str,
        user_id: str,
        messages: list[dict[str, str]],
    ) -> None:
        """
        Enqueue a background task that persists chat messages
        to the durable storage (PostgreSQL).
        """
        ...

    def enqueue_ingestion_task(
        self,
        session_id: str,
        user_id: str,
        document_id: str,
        file_key: str,
    ) -> None:
        """
        Enqueue a background task to process (chunk, embed, store)
        uploaded files from MinIO.
        """
        ...
