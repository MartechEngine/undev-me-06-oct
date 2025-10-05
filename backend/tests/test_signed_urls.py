from __future__ import annotations

import os
from datetime import datetime, timezone

import pytest

from app.services.signed_urls import generate_signed_url


def test_generate_signed_url_file_scheme(tmp_path):
    # Create a temp file
    p = tmp_path / "sample.txt"
    p.write_text("hello")
    uri = f"file://{p}"

    url, expires = generate_signed_url(str(uri), ttl_seconds=5)
    assert url == str(uri)
    # ISO8601 timestamp
    dt = datetime.fromisoformat(expires)
    assert dt.tzinfo is not None


def test_generate_signed_url_abs_path(tmp_path):
    # Create an absolute path
    p = tmp_path / "bin.dat"
    p.write_bytes(b"bin")

    url, _ = generate_signed_url(str(p), ttl_seconds=10)
    assert url.startswith("file://")
    assert os.path.isabs(url[7:])


@pytest.mark.skip(reason="gs:// signing requires GCS creds; covered in integration env")
def test_generate_signed_url_gs_uri_skipped():
    url, _ = generate_signed_url("gs://bucket/path/to/key", ttl_seconds=5)
    assert url.startswith("https://")
