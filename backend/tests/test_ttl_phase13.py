from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.services.ttl_policy import parse_duration, is_fresh, remaining_ttl_seconds, iso_utc
from app.services.data_banks import (
    store_external_api_payload,
    cached_payload_decision,
    ttl_response_headers,
)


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


def test_parse_duration_and_helpers():
    assert parse_duration("1s") == timedelta(seconds=1)
    assert parse_duration("2m") == timedelta(minutes=2)
    assert parse_duration("3h") == timedelta(hours=3)
    assert parse_duration("4d") == timedelta(days=4)
    # default seconds fallback
    assert parse_duration("15") == timedelta(seconds=15)

    now = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    future = now + timedelta(seconds=10)
    past = now - timedelta(seconds=5)

    assert is_fresh(future, now=now) is True
    assert is_fresh(past, now=now) is False

    assert remaining_ttl_seconds(future, now=now) == 10
    assert remaining_ttl_seconds(past, now=now) == 0

    # iso format contains 'Z' equivalent timezone info
    iso = iso_utc(now)
    assert iso.startswith("2025-01-01T12:00:00")


def test_cached_payload_decision_hit_stale_and_headers():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp

        try:
            _, SessionLocal = _setup_sqlite("test_phase13_ttl.db")
            with SessionLocal() as db:
                fetched = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
                payload = {"ok": True}
                params_hash = "ph1"

                # store a payload (ttl defaults via provider)
                row = store_external_api_payload(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash=params_hash,
                    payload=payload,
                    fetched_at=fetched,
                )

                # Fresh decision one hour later
                n = fetched + timedelta(hours=1)
                r, source, headers = cached_payload_decision(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash=params_hash,
                    now=n,
                )
                assert r is not None
                assert source == "cache"
                assert headers.get("x-cache-source") == "cache"
                assert "x-ttl-expires-at" in headers
                assert int(headers.get("x-ttl-remaining-seconds", "0")) > 0

                # Force refresh should still indicate cache (fresh) in headers
                r2, source2, headers2 = cached_payload_decision(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash=params_hash,
                    force_refresh=True,
                    now=n,
                )
                assert r2 is not None and source2 == "cache"
                assert headers2.get("x-cache-source") in ("cache", "cache-stale")

                # Stale decision after 2 days (24h default TTL expired)
                n2 = fetched + timedelta(days=2)
                r3, source3, headers3 = cached_payload_decision(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash=params_hash,
                    now=n2,
                )
                assert r3 is not None
                assert source3 == "cache-stale"
                assert headers3.get("x-cache-source") == "cache-stale"
                assert headers3.get("x-ttl-remaining-seconds") == "0"

                # Direct header utility
                hdrs = ttl_response_headers(row.ttl_expires_at, source="cache")
                assert hdrs.get("x-cache-source") == "cache"
                assert "x-ttl-expires-at" in hdrs
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
