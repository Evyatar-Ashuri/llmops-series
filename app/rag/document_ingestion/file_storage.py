import re
import uuid
from pathlib import Path
from typing import Iterable

from app.core.exceptions import DocumentPortalException
from app.core.logging import get_logger

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".pptx",
    ".md",
    ".csv",
    ".xlsx",
    ".xls",
    ".db",
    ".sqlite",
    ".sqlite3",
}

log = get_logger(__name__)


def save_uploaded_files(uploaded_files: Iterable, target_dir: Path) -> list[Path]:
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        saved: list[Path] = []

        for uploaded_file in uploaded_files:
            name = getattr(
                uploaded_file, "filename", getattr(uploaded_file, "name", "file")
            )
            ext = Path(name).suffix.lower()

            if ext not in SUPPORTED_EXTENSIONS:
                log.warning("Unsupported file skipped | filename=%s", name)
                continue

            safe_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", Path(name).stem).lower()
            fname = f"{safe_name}_{uuid.uuid4().hex[:6]}{ext}"
            output_path = target_dir / fname

            with open(output_path, "wb") as f:
                if hasattr(uploaded_file, "file") and hasattr(
                    uploaded_file.file, "read"
                ):
                    uploaded_file.file.seek(0)
                    f.write(uploaded_file.file.read())
                elif hasattr(uploaded_file, "read"):
                    data = uploaded_file.read()
                    if isinstance(data, memoryview):
                        data = data.tobytes()
                    f.write(data)
                else:
                    getbuffer = getattr(uploaded_file, "getbuffer", None)
                    if callable(getbuffer):
                        data = getbuffer()
                        if isinstance(data, memoryview):
                            data = data.tobytes()
                        f.write(data)
                    else:
                        raise ValueError(
                            "Unsupported uploaded file object; no readable interface"
                        )

            saved.append(output_path)
            log.info(
                "File saved for ingestion | uploaded=%s | saved_as=%s",
                name,
                output_path,
            )

        return saved

    except Exception as exc:
        raise DocumentPortalException("Failed to save uploaded files", exc) from exc
