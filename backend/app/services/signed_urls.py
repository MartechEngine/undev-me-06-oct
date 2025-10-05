from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Tuple
import os

from app.services.storage import GCSStorage
from app.services.metrics import SIGNED_URL_ISSUED, SIGNED_URL_ERRORS


def _parse_gs_uri(uri: str) -> Tuple[str, str]:
    # uri like gs://bucket/key
    without_scheme = uri[5:]
    bucket, key = without_scheme.split("/", 1)
    return bucket, key


def generate_signed_url(uri: str, *, ttl_seconds: int = 300) -> Tuple[str, str]:
    """Return (signed_url, expires_at_iso).
    - gs:// -> signed URL via google-cloud-storage
    - file:// or absolute path -> return file:// URL (no signing), with expiry metadata
    """
    ttl_seconds = max(1, min(int(ttl_seconds), 300))
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=ttl_seconds)
    expires_iso = expires_at.isoformat()

    if uri.startswith("gs://"):
        try:
            bucket, key = _parse_gs_uri(uri)
            storage = GCSStorage(bucket)
            # Generate signed URL using underlying client
            blob = storage.bucket.blob(key)
            url = blob.generate_signed_url(expires_at, method="GET")
            try:
                SIGNED_URL_ISSUED.labels(asset_type="gcs").inc()
            except Exception:
                pass
            return url, expires_iso
        except Exception:
            try:
                SIGNED_URL_ERRORS.labels(reason="gcs").inc()
            except Exception:
                pass
            raise

    # Local filesystem
    if uri.startswith("file://"):
        try:
            SIGNED_URL_ISSUED.labels(asset_type="file").inc()
        except Exception:
            pass
        return uri, expires_iso
    if os.path.isabs(uri):
        try:
            SIGNED_URL_ISSUED.labels(asset_type="file").inc()
        except Exception:
            pass
        return f"file://{uri}", expires_iso
    # If it's a relative path, resolve to abs
    try:
        SIGNED_URL_ISSUED.labels(asset_type="file").inc()
    except Exception:
        pass
    return f"file://{os.path.abspath(uri)}", expires_iso


def generate_signed_upload_url(bucket_name: str, key: str, *, content_type: str, ttl_seconds: int = 300) -> Tuple[str, str]:
    """Return (signed_upload_url, expires_at_iso) for a PUT upload to GCS.

    Requires google-cloud-storage to be configured. This does not create the object; it only
    issues a signed URL allowing the client to upload within the TTL window.
    """
    ttl_seconds = max(1, min(int(ttl_seconds), 300))
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=ttl_seconds)
    expires_iso = expires_at.isoformat()

    storage = GCSStorage(bucket_name)
    blob = storage.bucket.blob(key)
    url = blob.generate_signed_url(expires_at, method="PUT", content_type=content_type)
    try:
        SIGNED_URL_ISSUED.labels(asset_type="gcs_upload").inc()
    except Exception:
        pass
    return url, expires_iso




