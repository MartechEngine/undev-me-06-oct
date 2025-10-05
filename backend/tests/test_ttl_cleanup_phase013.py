from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.services.ttl_enforcer import cleanup_expired_payloads
from app.services.data_banks import store_external_api_payload
from app.models.external_api_payload import ExternalApiPayload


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


def test_cleanup_expired_payloads_deletes_only_expired_rows():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        try:
            _, SessionLocal = _setup_sqlite("test_phase13_cleanup.db")
            with SessionLocal() as db:
                now = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

                # Create one expired and one fresh payload
                expired_row = store_external_api_payload(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash="hash-expired",
                    payload={"ok": True, "type": "expired"},
                    fetched_at=now - timedelta(days=3),
                    ttl_expires_at=now - timedelta(days=1),
                )
                fresh_row = store_external_api_payload(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash="hash-fresh",
                    payload={"ok": True, "type": "fresh"},
                    fetched_at=now - timedelta(hours=1),
                    ttl_expires_at=now + timedelta(days=1),
                )

                # Sanity
                assert expired_row.id != fresh_row.id

                deleted = cleanup_expired_payloads(db, now=now)
                assert deleted == 1

                remaining = (
                    db.query(ExternalApiPayload.params_hash)
                    .order_by(ExternalApiPayload.id)
                    .all()
                )
                assert len(remaining) == 1
                assert remaining[0][0] == "hash-fresh"
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
