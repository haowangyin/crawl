from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from minio import Minio

from app.core.config import get_settings


settings = get_settings()


@dataclass
class StoredObject:
    storage_path: str
    public_url: str | None = None


class ObjectStorage(Protocol):
    def save_text(self, content: str, suffix: str = ".html", prefix: str = "raw") -> StoredObject:
        ...

    def read_text(self, storage_path: str) -> str:
        ...


class LocalObjectStorage:
    def __init__(self, root_dir: str) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def save_text(self, content: str, suffix: str = ".html", prefix: str = "raw") -> StoredObject:
        object_name = _build_object_name(prefix, suffix)
        full_path = self.root_dir / object_name
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        return StoredObject(storage_path=str(full_path).replace("\\", "/"))

    def read_text(self, storage_path: str) -> str:
        return Path(storage_path).read_text(encoding="utf-8")


class MinioObjectStorage:
    def __init__(self) -> None:
        self.client = Minio(
            endpoint=settings.object_storage_endpoint,
            access_key=settings.object_storage_access_key,
            secret_key=settings.object_storage_secret_key,
            secure=settings.object_storage_secure,
        )
        self.bucket = settings.object_storage_bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def save_text(self, content: str, suffix: str = ".html", prefix: str = "raw") -> StoredObject:
        from io import BytesIO

        object_name = _build_object_name(prefix, suffix)
        data = content.encode("utf-8")
        stream = BytesIO(data)
        self.client.put_object(
            bucket_name=self.bucket,
            object_name=object_name,
            data=stream,
            length=len(data),
            content_type="text/html; charset=utf-8",
        )
        return StoredObject(storage_path=f"s3://{self.bucket}/{object_name}")

    def read_text(self, storage_path: str) -> str:
        object_name = _extract_object_name(storage_path, self.bucket)
        response = self.client.get_object(self.bucket, object_name)
        try:
            return response.read().decode("utf-8")
        finally:
            response.close()
            response.release_conn()


def _build_object_name(prefix: str, suffix: str) -> str:
    now = datetime.utcnow()
    return f"{prefix}/{now:%Y/%m/%d}/{uuid4().hex}{suffix}"


def _extract_object_name(storage_path: str, bucket: str) -> str:
    prefix = f"s3://{bucket}/"
    if not storage_path.startswith(prefix):
        raise ValueError(f"Unsupported storage path: {storage_path}")
    return storage_path.removeprefix(prefix)


def get_object_storage() -> ObjectStorage:
    if settings.object_storage_enabled and settings.object_storage_mode == "minio":
        return MinioObjectStorage()
    return LocalObjectStorage(settings.object_storage_local_dir)
