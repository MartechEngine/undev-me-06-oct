from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.models.user import User
from app.models.project import Project
from app.models.crawled_page import CrawledPage
from app.models.scan_result import ScanResult
from app.services.data_banks import (
    store_external_api_payload,
    store_page_asset,
    write_scan_manifest_and_update,
    read_json_from_uri,
)
from app.services.object_keys import key_raw_json, key_screenshot, key_manifest, sidecar_meta_key


# --- Helpers ---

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


def _seed_minimal_graph(db, *, email: str = "user@example.com"):
    user = User(email=email, hashed_password="x")
    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(name="P1", user_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(project)

    page = CrawledPage(project_id=project.id, url="https://example.com/", url_checksum="a" * 40)
    db.add(page)
    db.commit()
    db.refresh(page)

    return user, project, page


# --- Tests ---

def test_store_external_api_payload_local_storage_and_db_row():
    with TemporaryDirectory() as tmp:
        # Force Local storage with save/restore to avoid leaking globals
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp

        # SQLite under /tmp avoids Windows bind-mount issues
        _, SessionLocal = _setup_sqlite("test_phase11_databanks1.db")

        try:
            with SessionLocal() as db:
                _seed_minimal_graph(db)

                fetched = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
                payload = {"ok": True, "n": 1}
                params_hash = "abc123"

                row = store_external_api_payload(
                    db,
                    provider="PageSpeed",
                    endpoint="psi",
                    params_hash=params_hash,
                    payload=payload,
                    fetched_at=fetched,
                    owner_project_id=None,
                    license_enforced=True,
                    cost_units=2,
                    cost_cents=5,
                )

                # File persisted
                assert os.path.isabs(row.gcs_uri) and os.path.exists(row.gcs_uri)
                assert row.checksum_sha256 == hashlib.sha256(
                    json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                ).hexdigest()

                # Sidecar meta persisted with expected fields
                key, _ = key_raw_json("PageSpeed", "psi", params_hash, fetched)
                meta_path = os.path.join(tmp, "raw", sidecar_meta_key(key))
                assert os.path.exists(meta_path)
                meta = json.loads(open(meta_path, "rb").read().decode("utf-8"))
                assert meta["provider"] == "PageSpeed"
                assert meta["endpoint"] == "psi"
                assert meta["params_hash"] == params_hash
                assert meta["checksum_sha256"] == row.checksum_sha256
                # Read back via helper
                assert read_json_from_uri(row.gcs_uri) == payload
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local


def test_store_page_asset_local_storage_and_db_row():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp

        _, SessionLocal = _setup_sqlite("test_phase11_databanks2.db")

        try:
            with SessionLocal() as db:
                _, project, page = _seed_minimal_graph(db)

                data = b"PNGDATA"
                asset = store_page_asset(
                    db,
                    project_id=project.id,
                    page_id=page.id,
                    asset_type="filmstrip",
                    data=data,
                    content_type="image/png",
                )

                assert os.path.isabs(asset.gcs_uri) and os.path.exists(asset.gcs_uri)
                assert asset.checksum_sha256 == hashlib.sha256(data).hexdigest()

                key, _ = key_screenshot(project.id, page.id, "filmstrip")
                meta_path = os.path.join(tmp, "project", sidecar_meta_key(key))
                assert os.path.exists(meta_path)
                meta = json.loads(open(meta_path, "rb").read().decode("utf-8"))
                assert meta["project_id"] == project.id
                assert meta["page_id"] == page.id
                assert meta["asset_type"] == "filmstrip"
                assert meta["checksum_sha256"] == asset.checksum_sha256
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local


def test_write_scan_manifest_and_update_sets_uri_and_writes_meta():
    with TemporaryDirectory() as tmp:
        prev_provider, prev_local = settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR
        settings.STORAGE_PROVIDER = "local"
        settings.LOCAL_STORAGE_DIR = tmp

        _, SessionLocal = _setup_sqlite("test_phase11_databanks3.db")

        try:
            with SessionLocal() as db:
                _, project, page = _seed_minimal_graph(db)

                scan = ScanResult(
                    project_id=project.id,
                    scan_id="scan-00000000-0000-0000-0000-000000000000",
                    page_id=page.id,
                    status="completed",
                )
                db.add(scan)
                db.commit()
                db.refresh(scan)

                manifest = {"evidence": [{"k": 1}], "summary": {"s": True}}

                scan = write_scan_manifest_and_update(db, scan, manifest)
                assert scan.evidence_manifest_uri
                assert os.path.exists(scan.evidence_manifest_uri)
                assert read_json_from_uri(scan.evidence_manifest_uri) == manifest

                key = key_manifest(project.id, scan.scan_id, page.id)
                meta_path = os.path.join(tmp, "project", sidecar_meta_key(key))
                assert os.path.exists(meta_path)
                meta = json.loads(open(meta_path, "rb").read().decode("utf-8"))
                body = json.dumps(manifest, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                expect_sum = hashlib.sha256(body).hexdigest()
                assert meta["checksum_sha256"] == expect_sum
                assert meta["project_id"] == project.id
                assert meta["scan_id"] == scan.scan_id
                assert meta["page_id"] == page.id
        finally:
            settings.STORAGE_PROVIDER, settings.LOCAL_STORAGE_DIR = prev_provider, prev_local
