from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from app.services.object_keys import (
    key_raw_json,
    key_facts_json,
    key_screenshot,
    key_manifest,
    sidecar_meta_key,
)
from app.services.storage import LocalStorage


def test_key_generators_deterministic_formats():
    ts = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

    key, ts_str = key_raw_json("PageSpeed", "psi", "abc123", ts)
    assert ts_str == "20250101T120000Z"
    assert key == "raw/pagespeed/psi/abc123/20250101T120000Z.json"

    facts_key = key_facts_json(123, 456, "deadbeef")
    assert facts_key == "facts/123/456/deadbeef.json"

    shot_key, shot_ts = key_screenshot(1, 2, "filmstrip", ts)
    assert shot_ts == ts_str
    assert shot_key == "screenshots/1/2/filmstrip-20250101T120000Z.png"

    man_key = key_manifest(7, 8, 9)
    assert man_key == "manifests/7/8/9.json"

    # sidecar
    assert sidecar_meta_key(key) == "raw/pagespeed/psi/abc123/20250101T120000Z.meta.json"
    assert sidecar_meta_key(facts_key) == "facts/123/456/deadbeef.meta.json"
    assert sidecar_meta_key(shot_key) == "screenshots/1/2/filmstrip-20250101T120000Z.meta.json"


def test_local_storage_put_get_delete_and_url():
    with TemporaryDirectory() as tmp:
        store = LocalStorage(base_dir=tmp)

        # Put JSON
        key = "raw/test/provider/x.json"
        uri = store.put_json(key, {"ok": True, "n": 1})
        assert os.path.exists(uri)
        # Exists
        assert store.exists(key)
        # Get back
        data = store.get_json(key)
        assert data == {"ok": True, "n": 1}
        # URL format
        url = store.url(key)
        assert url.startswith("file://")
        assert os.path.isabs(url[7:])

        # Put bytes and read
        bkey = "screenshots/1/2/snap.png"
        store.put_bytes(bkey, b"binary", content_type="image/png")
        assert store.get_bytes(bkey) == b"binary"

        # Delete
        store.delete(bkey)
        assert not store.exists(bkey)
