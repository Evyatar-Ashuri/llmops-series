from uuid import UUID, uuid5

from app.core.exceptions import DocumentPortalException
from app.core.logging import get_logger
from app.core.model_loader import model_loader
from app.utils.config_loader import load_config

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client.http import models

log = get_logger(__name__)


class QdrantRepository:
    def __init__(self) -> None:
        self.config = load_config()
        self.embeddings = model_loader.load_embeddings()

    def _client(self):
        try:
            retriever_cfg = self.config.get("retriever", {})
            host = retriever_cfg.get("host", "localhost")
            port = retriever_cfg.get("port", 6333)

            return QdrantClient(host=host, port=port)
        except Exception as exc:
            raise DocumentPortalException(
                "Failed to create Qdrant client", exc
            ) from exc

    def _collection_name(self) -> str:
        retriever_cfg = self.config.get("retriever", {})
        return retriever_cfg.get("collection_name", "document_chunks")

    def ensure_collection(self) -> None:
        try:
            client = self._client()
            collection_name = self._collection_name()

            existing = [c.name for c in client.get_collections().collections]
            if collection_name in existing:
                return

            vector_size = len(self.embeddings.embed_query("test"))

            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE,
                ),
            )

            log.info(
                "Created Qdrant collection | name=%s size=%s",
                collection_name,
                vector_size,
            )

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to ensure Qdrant collection", exc
            ) from exc

    def add_documents(
        self,
        documents: list[Document],
        session_id: str,
        document_id: UUID,
    ) -> None:
        try:
            self.ensure_collection()

            collection_name = self._collection_name()
            retriever_cfg = self.config.get("retriever", {})
            host = retriever_cfg.get("host", "localhost")
            port = retriever_cfg.get("port", 6333)

            chunk_ids: list[str] = []

            for index, doc in enumerate(documents):
                doc.metadata = doc.metadata or {}
                doc.metadata["session_id"] = session_id
                doc.metadata["document_id"] = str(document_id)
                doc.metadata["chunk_index"] = index

                chunk_id = uuid5(document_id, f"chunk:{index}")
                chunk_ids.append(str(chunk_id))

            vectorstore = QdrantVectorStore.from_existing_collection(
                embedding=self.embeddings,
                url=f"http://{host}:{port}",
                collection_name=collection_name,
            )

            vectorstore.add_documents(
                documents=documents,
                ids=chunk_ids,
            )

            log.info(
                "Stored documents in Qdrant | "
                "session_id=%s document_id=%s count=%s",
                session_id,
                document_id,
                len(documents),
            )

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to add documents to Qdrant", exc
            ) from exc

    def get_retriever(self, session_id: str):
        try:
            retriever_cfg = self.config.get("retriever", {})
            collection_name = self._collection_name()
            host = retriever_cfg.get("host", "localhost")
            port = retriever_cfg.get("port", 6333)
            top_k = retriever_cfg.get("top_k", 10)
            search_type = retriever_cfg.get("search_type", "mmr")
            fetch_k = retriever_cfg.get("fetch_k", 20)
            lambda_mult = retriever_cfg.get("lambda_mult", 0.5)

            vectorstore = QdrantVectorStore.from_existing_collection(
                embedding=self.embeddings,
                url=f"http://{host}:{port}",
                collection_name=collection_name,
            )

            search_kwargs = {
                "k": top_k,
                "filter": models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.session_id",
                            match=models.MatchValue(value=session_id),
                        )
                    ]
                ),
            }

            if search_type == "mmr":
                search_kwargs["fetch_k"] = fetch_k
                search_kwargs["lambda_mult"] = lambda_mult

            return vectorstore.as_retriever(
                search_type=search_type,
                search_kwargs=search_kwargs,
            )

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to create Qdrant retriever", exc
            ) from exc


    def delete_by_session_id(self, session_id: str) -> int:
        try:
            client = self._client()
            collection_name = self._collection_name()
            session_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="metadata.session_id",
                        match=models.MatchValue(value=session_id),
                    )
                ]
            )

            count_result = client.count(
                collection_name=collection_name,
                count_filter=session_filter,
                exact=True,
            )
            vector_count = int(count_result.count)

            if vector_count > 0:
                client.delete(
                    collection_name=collection_name,
                    points_selector=models.FilterSelector(filter=session_filter),
                )

            log.info(
                "Deleted %s vectors from session %s",
                vector_count,
                session_id,
            )
            return vector_count

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to delete Qdrant vectors for session", exc
            ) from exc


qdrant_repository = QdrantRepository()
