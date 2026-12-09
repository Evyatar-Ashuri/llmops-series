from typing import Protocol
from uuid import UUID


class DocumentRepository(Protocol):

    async def create_if_not_exists(
        self,
        *,
        session_id: UUID,
        filename: str,
        file_hash: str,
        file_key: str,
        file_size: int,
    ) -> UUID | None:
        ...
    
    async def get_status(
        self,
        document_id: UUID,
    ) -> str | None:
        ...

    async def update_status(
        self,
        document_id: UUID,
        status: str,
    ) -> None:
        ...
