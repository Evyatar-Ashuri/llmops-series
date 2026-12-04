from pathlib import Path

from minio import Minio
from minio.error import S3Error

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

    async def list_objects(self, prefix: str) -> list[str]:
        return [
            item.object_name
            for item in self.client.list_objects(
                self.bucket_name,
                prefix=prefix,
                recursive=True,
            )
        ]

    async def delete_object(self, object_name: str) -> None:
        try:
            self.client.remove_object(self.bucket_name, object_name)
        except S3Error as exc:
            if exc.code != "NoSuchKey":
                raise

    async def delete_objects_by_prefix(self, prefix: str) -> int:
        object_names = await self.list_objects(prefix)
        deleted_count = 0

        for object_name in object_names:
            try:
                await self.delete_object(object_name)
                deleted_count += 1
            except S3Error as exc:
                if exc.code != "NoSuchKey":
                    raise

        return deleted_count
