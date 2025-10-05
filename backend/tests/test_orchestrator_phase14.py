from __future__ import annotations

import os
import threading
import time
from datetime import datetime, timezone
from tempfile import TemporaryDirectory, gettempdir
from typing import Callable

from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.models.external_api_payload import ExternalApiPayload
from app.services.data_banks import get_or_fetch_external_api_payload


def _setup_sqlite(db_name: str):
    # Ensure a clean DB per test run to avoid UNIQUE constraint conflicts (cross-platform)
    tmpdir = gettempdir()
    db_path = os.path.join(tmpdir, db_name)
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except FileNotFoundError:
            pass
    # Use sqlite:/// absolute path (cross-platform). SQLAlchemy handles Windows paths.
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine, TestingSessionLocal


def test_orchestrator_miss_then_cache_hit_skips_fetch():
    with TemporaryDirectory() as tmp:
        # Force Local storage and isolate settings
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        try:
            _, SessionLocal = _setup_sqlite("test_phase14_orch_hit.db")
            with SessionLocal() as db:
                provider = "PageSpeed"
                endpoint = "psi"
                params = {"url": "https://example.com/", "strategy": "mobile"}

                calls = {"n": 0}

                def fetcher():
                    calls["n"] += 1
                    return {"ok": True, "v": calls["n"]}

                # First call: miss -> fetch
                row1, headers1 = get_or_fetch_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params=params,
                    fetcher=fetcher,
                )
                assert row1 is not None
                assert headers1.get("x-cache-source") == "provider"
                assert calls["n"] == 1

                # Second call: hit -> should not call fetcher
                row2, headers2 = get_or_fetch_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params=params,
                    fetcher=fetcher,
                )
                assert row2.id == row1.id
                assert headers2.get("x-cache-source") in {"cache", "cache-stale"}
                assert calls["n"] == 1  # unchanged, fetcher skipped on cache hit
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local


def test_orchestrator_force_refresh_fetches_again_and_creates_new_row_when_payload_differs():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        try:
            _, SessionLocal = _setup_sqlite("test_phase14_orch_force.db")
            with SessionLocal() as db:
                provider = "PageSpeed"
                endpoint = "psi"
                params = {"url": "https://example.com/", "strategy": "desktop"}

                def fetcher_v1():
                    return {"res": 1}

                row1, headers1 = get_or_fetch_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params=params,
                    fetcher=fetcher_v1,
                )
                assert headers1.get("x-cache-source") == "provider"

                # Force refresh with different payload -> expect a new DB row (checksum differs)
                def fetcher_v2():
                    return {"res": 2}

                row2, headers2 = get_or_fetch_external_api_payload(
                    db,
                    provider=provider,
                    endpoint=endpoint,
                    params=params,
                    fetcher=fetcher_v2,
                    force_refresh=True,
                )
                assert headers2.get("x-cache-source") == "provider"
                assert row2.id != row1.id

                # Confirm there are 2 rows for same params_hash
                count = (
                    db.query(func.count(ExternalApiPayload.id))
                    .filter(
                        ExternalApiPayload.provider == provider,
                        ExternalApiPayload.endpoint == endpoint,
                        ExternalApiPayload.params_hash == row1.params_hash,
                    )
                    .scalar()
                )
                assert count == 2
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local


def test_orchestrator_singleflight_fetcher_called_once_under_concurrency():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local, prev_url, prev_dev = (
            settings.STORAGE_PROVIDER,
            settings.LOCAL_STORAGE_DIR,
            settings.REDIS_URL,
            settings.DEV_MODE,
        )
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp
        # Force singleflight to fallback to in-process lock by making Redis URL invalid in DEV
        settings.REDIS_URL = "redis://localhost:63999/0"
        settings.DEV_MODE = True
        try:
            _, SessionLocal = _setup_sqlite("test_phase14_orch_sf.db")

            provider = "PageSpeed"
            endpoint = "psi"
            params = {"url": "https://example.com/", "strategy": "mobile"}

            calls = {"n": 0}
            lock = threading.Lock()

            def fetcher():
                # Only one thread should execute this
                with lock:
                    calls["n"] += 1
                # Hold to widen the concurrent window
                time.sleep(0.15)
                return {"ok": True}

            results = []

            def worker():
                with SessionLocal() as db:
                    row, headers = get_or_fetch_external_api_payload(
                        db,
                        provider=provider,
                        endpoint=endpoint,
                        params=params,
                        fetcher=fetcher,
                    )
                    results.append((row.id, headers.get("x-cache-source")))

            threads = [threading.Thread(target=worker) for _ in range(5)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # Exactly one provider fetch
            assert calls["n"] == 1
            # All threads should observe the same row id
            ids = {rid for rid, _ in results}
            assert len(ids) == 1
            # At least one sees provider, others likely see cache/cache-stale depending on timing
            sources = {src for _, src in results}
            assert sources.issubset({"provider", "cache", "cache-stale"})
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
            settings.REDIS_URL, settings.DEV_MODE = prev_url, prev_dev
