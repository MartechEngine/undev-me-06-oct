from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional, Protocol
from app.core.config import settings

try:
    # Optional until we enable GCS in environments
    from google.cloud import storage as gcs  # type: ignore
except Exception:  # pragma: no cover - not required for LocalStorage tests
    gcs = None  # type: ignore


class Storage(Protocol):
    def put_bytes(self, key: str, data: bytes, content_type: Optional[str] = None) -> str: ...
    def put_json(self, key: str, obj: dict) -> str: ...
    def get_bytes(self, key: str) -> bytes: ...
    def get_json(self, key: str) -> dict: ...
    def exists(self, key: str) -> bool: ...
    def delete(self, key: str) -> None: ...
    def url(self, key: str) -> str: ...


@dataclass
class LocalStorage:
    base_dir: str

    def _path(self, key: str) -> str:
        p = os.path.join(self.base_dir, key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def put_bytes(self, key: str, data: bytes, content_type: Optional[str] = None) -> str:
        path = self._path(key)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def put_json(self, key: str, obj: dict) -> str:
        data = json.dumps(obj, separators=(",", ":"))
        return self.put_bytes(key, data.encode("utf-8"), content_type="application/json")

    def get_bytes(self, key: str) -> bytes:
        path = self._path(key)
        with open(path, "rb") as f:
            return f.read()

    def get_json(self, key: str) -> dict:
        return json.loads(self.get_bytes(key).decode("utf-8"))

    def exists(self, key: str) -> bool:
        return os.path.exists(self._path(key))

    def delete(self, key: str) -> None:
        path = self._path(key)
        if os.path.exists(path):
            os.remove(path)

    def url(self, key: str) -> str:
        return f"file://{os.path.abspath(self._path(key))}"


class GCSStorage:
    def __init__(self, bucket_name: str, client: Optional["gcs.Client"] = None):
        if gcs is None:
            raise RuntimeError("google-cloud-storage not available; install dependency and configure credentials")
        self.client = client or gcs.Client()
        self.bucket = self.client.bucket(bucket_name)
        self.bucket_name = bucket_name

    def put_bytes(self, key: str, data: bytes, content_type: Optional[str] = None) -> str:
        blob = self.bucket.blob(key)
        blob.upload_from_string(data, content_type=content_type)
        return f"gs://{self.bucket_name}/{key}"

    def put_json(self, key: str, obj: dict) -> str:
        data = json.dumps(obj, separators=(",", ":")).encode("utf-8")
        return self.put_bytes(key, data, content_type="application/json")

    def get_bytes(self, key: str) -> bytes:
        blob = self.bucket.blob(key)
        return blob.download_as_bytes()

    def get_json(self, key: str) -> dict:
        return json.loads(self.get_bytes(key).decode("utf-8"))

    def exists(self, key: str) -> bool:
        blob = self.bucket.blob(key)
        return blob.exists()

    def delete(self, key: str) -> None:
        blob = self.bucket.blob(key)
        blob.delete()

    def url(self, key: str) -> str:
        # Not a signed URL; just the canonical gs:// URI. Signed URLs will be handled in Phase 1.5.
        return f"gs://{self.bucket_name}/{key}"


# Factories for app usage
def get_storage_raw() -> Storage:
    if settings.STORAGE_PROVIDER.lower() == "gcs" and settings.GCS_BUCKET_RAW:
        return GCSStorage(settings.GCS_BUCKET_RAW)
    base = os.path.join(settings.LOCAL_STORAGE_DIR, "raw")
    return LocalStorage(base)


def get_storage_project() -> Storage:
    if settings.STORAGE_PROVIDER.lower() == "gcs" and settings.GCS_BUCKET_PROJECT:
        return GCSStorage(settings.GCS_BUCKET_PROJECT)
    base = os.path.join(settings.LOCAL_STORAGE_DIR, "project")
    return LocalStorage(base)




