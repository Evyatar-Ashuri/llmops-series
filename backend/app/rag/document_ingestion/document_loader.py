from pathlib import Path
from typing import Iterable

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document

from app.core.exceptions import DocumentPortalException
from app.core.logging import GLOBAL_LOGGER as log

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def load_documents(paths: Iterable[Path]) -> list[Document]:
    docs: list[Document] = []

    try:
        for path in paths:
            ext = path.suffix.lower()

            if ext == ".pdf":
                loader = PyPDFLoader(str(path))
            elif ext == ".docx":
                loader = Docx2txtLoader(str(path))
            elif ext == ".txt":
                loader = TextLoader(str(path), encoding="utf-8")
            else:
                log.warning("Unsupported extension skipped | path=%s", path)
                continue

            docs.extend(loader.load())

        log.info("Documents loaded | count=%s", len(docs))
        return docs

    except Exception as exc:
        raise DocumentPortalException("Error loading documents", exc) from exc
