from typing import Protocol, BinaryIO
from pathlib import Path


class FileStorage(Protocol):
    async def upload_file(self, file_obj: BinaryIO, object_name: str) -> str: ...
    async def download_file(self, object_name: str, destination_path: Path) -> None: ...
