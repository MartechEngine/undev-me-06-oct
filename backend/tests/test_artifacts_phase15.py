from __future__ import annotations

import os
from io import BytesIO
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints import artifacts as artifacts_router
from app.core import dependencies as core_deps
from app.db.base import Base
from app.auth import actions, security
from app.crud import project as project_crud
from app.models.scan_result import ScanResult
from app.services.data_banks import write_scan_manifest_and_update, store_page_asset
from app.core.config import settings


# --- Test app and DB setup ---
# Use in-memory SQLite with StaticPool to avoid filesystem I/O inside containers
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI()
app.include_router(artifacts_router.router, prefix="/api/v1", tags=["artifacts"]) 


def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override core get_db to use testing DB
app.dependency_overrides[core_deps.get_db] = get_test_db


def _make_user(db: Session, email: str = "owner@example.com", password: str = "secret"):
    existing = actions.get_user_by_email(db, email=email)
    if existing:
        return existing
    UserCreate = __import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate
    return actions.create_user(db, user=UserCreate(email=email, password=password))


def _auth_header_for(email: str) -> dict:
    token = security.create_access_token(subject=email)
    return {"Authorization": f"Bearer {token}"}


client = TestClient(app)


def test_manifest_injects_signed_urls_file_scheme(tmp_path, monkeypatch):
    # Use tmp directory for local storage
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path), raising=False)

    with TestingSessionLocal() as db:
        user = _make_user(db, email="u1@example.com")
        proj = project_crud.create_project(db, user_id=user.id, name="Site A")

        # Create ScanResult row
        scan = ScanResult(
            project_id=proj.id,
            scan_id="scan-abc",
            page_id=None,
            status="completed",
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        # A temp file to reference in manifest
        f = tmp_path / "evidence.bin"
        f.write_bytes(b"data")
        manifest = {
            "evidence": [
                {"type": "screenshot", "uri": str(f)},
                {"type": "other"},
            ]
        }
        write_scan_manifest_and_update(db, scan, manifest)
        # Call endpoint
        res = client.get(
            f"/api/v1/projects/{proj.id}/scans/{scan.scan_id}/manifest",
            headers=_auth_header_for(user.email),
            params={"ttl_seconds": 5},
        )
        assert res.status_code == 200, res.text
        body = res.json()
        assert isinstance(body.get("evidence"), list)
        first = body["evidence"][0]
        assert first["signed_url"].startswith("file://")
        assert os.path.isabs(first["signed_url"][7:])
        # expires_at is ISO
        from datetime import datetime as _dt
        _ = _dt.fromisoformat(first["expires_at"])  # will raise if invalid


def test_asset_signed_url_ok_and_rbac(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path), raising=False)

    with TestingSessionLocal() as db:
        owner = _make_user(db, email="owner2@example.com")
        other = _make_user(db, email="intruder@example.com")
        proj = project_crud.create_project(db, user_id=owner.id, name="Site B")

        # Store an asset via service (writes to LocalStorage and DB)
        asset = store_page_asset(
            db,
            project_id=proj.id,
            page_id=1,
            asset_type="screenshot",
            data=b"img",
            content_type="image/png",
        )

        # Owner can fetch signed URL
        r_ok = client.get(
            f"/api/v1/projects/{proj.id}/assets/{asset.id}/signed-url",
            headers=_auth_header_for(owner.email),
        )
        assert r_ok.status_code == 200, r_ok.text
        data_ok = r_ok.json()
        assert data_ok["asset_id"] == asset.id
        assert data_ok["project_id"] == proj.id
        assert data_ok["signed_url"].startswith("file://")

        # Other user should get 404 due to RBAC/ownership
        r_forbidden = client.get(
            f"/api/v1/projects/{proj.id}/assets/{asset.id}/signed-url",
            headers=_auth_header_for(other.email),
        )
        assert r_forbidden.status_code == 404


def test_asset_signed_url_not_found(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path), raising=False)

    with TestingSessionLocal() as db:
        user = _make_user(db, email="nf@example.com")
        proj = project_crud.create_project(db, user_id=user.id, name="Site C")

    # Nonexistent asset id
    r = client.get(
        f"/api/v1/projects/{proj.id}/assets/999999/signed-url",
        headers=_auth_header_for("nf@example.com"),
    )
    assert r.status_code == 404
