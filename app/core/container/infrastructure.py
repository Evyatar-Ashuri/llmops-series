from functools import lru_cache

from minio import Minio
from redis import Redis


@lru_cache
def redis_client() -> Redis:
    return Redis(
        host="redis",
        port=6379,
        decode_responses=True,
    )


@lru_cache
def minio_client() -> Minio:
    return Minio(
        endpoint="minio:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        secure=False,
    )
