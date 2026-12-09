import hashlib
from typing import BinaryIO

HASH_CHUNK_SIZE = 1024 * 1024  # 1 MiB


def calculate_file_hash(file: BinaryIO) -> str:
    """Calculate the SHA-256 hash of a file using bounded memory."""
    sha256 = hashlib.sha256()

    file.seek(0)

    try:
        while chunk := file.read(HASH_CHUNK_SIZE):
            sha256.update(chunk)

        return sha256.hexdigest()

    finally:
        file.seek(0)
