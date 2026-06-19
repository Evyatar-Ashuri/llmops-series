from pathlib import Path
from minio import Minio

from app.domain.repositories.file_storage import FileStorage


class MinioFileStorage(FileStorage):
    def __init__(self, client: Minio, bucket_name: str):
        self.client = client
        self.bucket_name = bucket_name

        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)

    async def upload_file(self, file_obj, object_name: str) -> str:
        file_obj.seek(0)
        data = file_obj.read()

        from io import BytesIO

        self.client.put_object(
            self.bucket_name,
            object_name,
            BytesIO(data),
            length=len(data),
        )
        return object_name

    async def download_file(self, object_name: str, destination_path: Path) -> None:
        self.client.fget_object(self.bucket_name, object_name, str(destination_path))
