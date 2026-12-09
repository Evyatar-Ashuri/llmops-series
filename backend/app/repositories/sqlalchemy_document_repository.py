from uuid import UUID, uuid4

from sqlalchemy import select, update, func

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document


class SQLAlchemyDocumentRepository:

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def get_status(
        self,
        document_id: UUID,
    ) -> str | None:

        statement = select(Document.status).where(
            Document.id == document_id
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none()


    async def update_status(
        self,
        document_id: UUID,
        status: str,
    ) -> None:

        statement = (
            update(Document)
            .where(Document.id == document_id)
            .values(
                status=status,
                updated_at=func.now(),
            )
        )

        await self.db.execute(statement)

    async def create_if_not_exists(
        self,
        *,
        session_id: UUID,
        filename: str,
        file_hash: str,
        file_key: str,
        file_size: int,
    ) -> UUID | None:

        statement = (
            insert(Document)
            .values(
                id=uuid4(),
                session_id=session_id,
                filename=filename,
                file_hash=file_hash,
                file_key=file_key,
                file_size=file_size,
                status="pending",
            )
            .on_conflict_do_nothing(
                constraint="uq_documents_session_file_hash",
            )
            .returning(Document.id)
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none()
