from pathlib import Path

from fastapi import UploadFile


SUPPORTED_EXTENSIONS = frozenset({
    ".pdf",
    ".docx",
    ".txt",
    ".pptx",
    ".md",
    ".csv",
    ".xlsx",
    ".xls",
})

MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_BATCH_SIZE = 100 * 1024 * 1024
MAX_FILES_PER_REQUEST = 5


class FileValidationError(ValueError):
    pass


def validate_uploaded_files(files: list[UploadFile]) -> None:
    """Validate the entire batch before performing side effects."""

    if not files:
        raise FileValidationError("No files provided")

    if len(files) > MAX_FILES_PER_REQUEST:
        raise FileValidationError(
            f"Maximum {MAX_FILES_PER_REQUEST} files per request"
        )

    total_size = 0

    for file in files:
        if not file.filename:
            raise FileValidationError("Missing filename")

        if len(file.filename) > 255:
            raise FileValidationError("Filename is too long")

        extension = Path(file.filename).suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            raise FileValidationError(
                f"Unsupported file type: {extension}"
            )

        if file.size is None:
            raise FileValidationError(
                f"Unknown file size: {file.filename}"
            )

        if file.size <= 0:
            raise FileValidationError(
                f"Empty file: {file.filename}"
            )

        if file.size > MAX_FILE_SIZE:
            raise FileValidationError(
                f"File exceeds 25 MiB: {file.filename}"
            )

        total_size += file.size

    if total_size > MAX_BATCH_SIZE:
        raise FileValidationError(
            "Total upload size exceeds 100 MiB"
        )
