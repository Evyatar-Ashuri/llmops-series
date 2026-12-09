from app.domain.repositories.task_queue import TaskQueue


class CeleryTaskQueue(TaskQueue):
    def enqueue_persist_chat_messages(
        self,
        *,
        session_id: str,
        user_id: str,
        messages: list[dict[str, str]],
    ) -> None:
        from app.worker.tasks.chat_tasks import persist_chat_messages

        persist_chat_messages.delay(
            session_id=session_id,
            user_id=user_id,
            messages=messages,
        )

    def enqueue_ingestion_task(
        self,
        session_id: str,
        user_id: str,
        document_id: str,
        file_key: str,
    ) -> None:
        from app.worker.tasks.ingestion_tasks import ingest_document_task

        ingest_document_task.delay(
            session_id=session_id,
            user_id=user_id,
            document_id=document_id,
            file_key=file_key,
        )
