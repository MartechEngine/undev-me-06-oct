import os
import json
import uuid
import pytest

try:
    from google.cloud import storage as gcs  # type: ignore
    _gcs_available = True
except Exception:  # pragma: no cover - optional dep
    _gcs_available = False

from app.services.storage import GCSStorage

# Skip unless explicitly enabled to avoid requiring credentials in normal runs
RUN_GCS = os.environ.get("RUN_GCS_TESTS", "").lower() in {"1", "true", "yes"}
BUCKET = os.environ.get("GCS_BUCKET_RAW") or os.environ.get("GCS_BUCKET_PROJECT")

skip_reason = "GCS integration disabled (set RUN_GCS_TESTS=1 and GCS_BUCKET_* envs) or google-cloud-storage unavailable"
pytestmark = pytest.mark.skipif(not (RUN_GCS and _gcs_available and BUCKET), reason=skip_reason)


@pytest.fixture(scope="module")
def gcs_storage():
    # Use default client credentials (service account via GOOGLE_APPLICATION_CREDENTIALS or ADC)
    return GCSStorage(bucket_name=BUCKET)


def test_put_get_delete_bytes(gcs_storage: GCSStorage):
    key = f"itests/{uuid.uuid4()}.txt"
    data = b"hello-gcs"
    uri = gcs_storage.put_bytes(key, data, content_type="text/plain")
    assert uri.startswith("gs://")

    fetched = gcs_storage.get_bytes(key)
    assert fetched == data
    assert gcs_storage.exists(key) is True

    # cleanup
    gcs_storage.delete(key)
    assert gcs_storage.exists(key) is False


def test_put_get_json(gcs_storage: GCSStorage):
    key = f"itests/{uuid.uuid4()}.json"
    obj = {"a": 1, "b": "x"}
    uri = gcs_storage.put_json(key, obj)
    assert uri.startswith("gs://")

    out = gcs_storage.get_json(key)
    assert out == obj

    # cleanup
    gcs_storage.delete(key)
