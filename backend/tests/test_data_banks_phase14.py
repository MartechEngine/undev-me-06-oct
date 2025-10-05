from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.models.external_api_payload import ExternalApiPayload
from app.services.data_banks import store_external_api_payload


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


def test_store_external_api_payload_idempotent_by_hash_and_checksum():
    with TemporaryDirectory() as tmp:
        # Force Local storage with save/restore to avoid leaking globals
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        try:
            _, SessionLocal = _setup_sqlite("test_phase14_idempotency.db")
            with SessionLocal() as db:
                provider = "PageSpeed"
                endpoint = "psi"
                params_hash = "hash-xyz"
                payload = {"ok": True, "n": 7}
                t1 = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
                t2 = t1 + timedelta(seconds=5)

                row1 = store_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params_hash=params_hash,
                    payload=payload,
                    fetched_at=t1,
                )

                # Second call with same logical identity (same params_hash + checksum)
                row2 = store_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params_hash=params_hash,
                    payload=payload,
                    fetched_at=t2,
                )

                # Should return the existing row and not insert another
                assert row2.id == row1.id
                # Ensure there's only one DB row for this tuple
                count = db.query(func.count(ExternalApiPayload.id)).filter(
                    ExternalApiPayload.provider == provider,
                    ExternalApiPayload.endpoint == endpoint,
                    ExternalApiPayload.params_hash == params_hash,
                ).scalar()
                assert count == 1
                # And the URI remains the same (since the existing row was reused)
                assert row2.gcs_uri == row1.gcs_uri
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
