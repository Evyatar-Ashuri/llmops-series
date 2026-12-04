from pathlib import Path
from typing import Iterable

from app.core.exceptions import DocumentPortalException
from app.core.logging import GLOBAL_LOGGER as log
from app.core.model_loader import ModelLoader
from app.rag.document_ingestion.document_loader import load_documents
from app.rag.document_ingestion.file_storage import save_uploaded_files
from app.rag.document_ingestion.splitter import split_documents
from app.repositories.qdrant_repository import qdrant_repository


class ChatIngestor:
    def __init__(self, session_id: str) -> None:
        if not session_id:
            raise ValueError("session_id is required")

        self.session_id = session_id
        self.model_loader = ModelLoader()

        log.info("ChatIngestor initialized | session_id=%s", self.session_id)

    def build_retriever(
        self,
        uploaded_files: Iterable,
        target_dir: Path,
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        k: int = 5,
        search_type: str = "mmr",
        fetch_k: int = 20,
        lambda_mult: float = 0.5,
    ):
        try:
            paths = save_uploaded_files(uploaded_files, target_dir)
            return self.build_retriever_from_paths(
                paths=paths,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                k=k,
                search_type=search_type,
                fetch_k=fetch_k,
                lambda_mult=lambda_mult,
            )

        except Exception as exc:
            raise DocumentPortalException("Failed to build retriever", exc) from exc

    def build_retriever_from_paths(
        self,
        paths: Iterable[Path],
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        k: int = 5,
        search_type: str = "mmr",
        fetch_k: int = 20,
        lambda_mult: float = 0.5,
    ):
        try:
            docs = load_documents(paths)

            if not docs:
                raise ValueError("No valid documents loaded")

            chunks = split_documents(
                docs,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )

            qdrant_repository.add_documents(
                documents=chunks,
                session_id=self.session_id,
            )

            log.info(
                "Qdrant collection updated | session_id=%s | chunks=%s",
                self.session_id,
                len(chunks),
            )

            return qdrant_repository.get_retriever(session_id=self.session_id)

        except Exception as exc:
            raise DocumentPortalException(
                "Failed to build retriever from paths",
                exc,
            ) from exc
