from app.core.exceptions import DocumentPortalException
from app.repositories.qdrant_repository import qdrant_repository


class QdrantRetrieverLoader:
    def load(
        self,
        session_id: str,
        k: int = 5,
        search_type: str = "mmr",
        fetch_k: int = 20,
        lambda_mult: float = 0.5,
    ):
        try:
            if not session_id:
                raise ValueError("session_id is required")

            return qdrant_repository.get_retriever(
                session_id=session_id,
                k=k,
                search_type=search_type,
                fetch_k=fetch_k,
                lambda_mult=lambda_mult,
            )

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to load retriever from Qdrant", exc
            ) from exc
