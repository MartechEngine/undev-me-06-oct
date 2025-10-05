from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.services.params_hash import canonical_params, params_hash as make_params_hash
from app.services.data_banks import store_external_api_payload_from_params, read_json_from_uri


def _setup_sqlite(db_name: str):
    # Ensure a clean DB per test run to avoid UNIQUE constraint conflicts
    db_path = f"/tmp/{db_name}"
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except FileNotFoundError:
            pass
    engine = create_engine(f"sqlite:////tmp/{db_name}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine, TestingSessionLocal


def test_store_external_api_payload_from_params_and_sidecar():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        try:
            _, SessionLocal = _setup_sqlite("test_phase12_from_params.db")
            with SessionLocal() as db:
                fetched = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
                provider = "psi"
                endpoint = "psi"
                params = {"url": "https://EXAMPLE.com/", "strategy": "mobile", "token": "DROP"}
                payload = {"ok": True, "n": 42}

                # Canonical reference and expected hash
                canon = canonical_params(provider, endpoint, params)
                expected_hash = make_params_hash(canon)

                row = store_external_api_payload_from_params(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params=params,
                    payload=payload,
                    fetched_at=fetched,
                )

                # DB fields
                assert row.provider.lower() == provider
                assert row.endpoint == endpoint
                assert row.params_hash == expected_hash
                assert row.gcs_uri  # file://...

                # Verify stored JSON and sidecar metadata exist and match
                data = read_json_from_uri(row.gcs_uri)
                assert data == payload

                # Sidecar path is *.meta.json next to object
                if row.gcs_uri.startswith("file://"):
                    path = row.gcs_uri[7:]
                else:
                    path = row.gcs_uri
                sidecar = path[:-5] + ".meta.json"  # replace .json with .meta.json
                assert os.path.exists(sidecar)
                with open(sidecar, "rb") as f:
                    meta = json.loads(f.read().decode("utf-8"))
                assert meta["provider"].lower() == provider
                assert meta["endpoint"] == endpoint
                assert meta["params_hash"] == expected_hash
                assert meta["content_type"] == "application/json"
                assert isinstance(meta["bytes"], int) and meta["bytes"] > 0
                assert "ttl_expires_at" in meta  # derived from TTL policy
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
