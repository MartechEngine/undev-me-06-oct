import os
import time
import uuid
from datetime import datetime
from io import BytesIO

import pytest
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
from app.models.crawled_page import CrawledPage
from app.services.data_banks import write_scan_manifest_and_update, store_page_asset
from app.services.signed_urls import generate_signed_url
from app.models.user import User  # ensure table registration
from app.models.project import Project  # ensure table registration


# --- Test app and DB setup ---
# Use in-memory SQLite with StaticPool so the same connection is reused across sessions/threads
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,  # keep attributes accessible after commit for tests
)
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


def _make_user(db: Session, email: str = "artifacter@example.com", password: str = "secret"):
    existing = actions.get_user_by_email(db, email=email)
    if existing:
        return existing
    UserCreate = __import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate
    return actions.create_user(db, user=UserCreate(email=email, password=password))


def _auth_header_for(email: str) -> dict:
    token = security.create_access_token(subject=email)
    return {"Authorization": f"Bearer {token}"}


client = TestClient(app)


def test_get_scan_manifest_inlines_signed_urls_local():
    # Arrange: user + project + scan with manifest
    with TestingSessionLocal() as db:
        user = _make_user(db)
        proj = project_crud.create_project(db, user_id=user.id, name="Artifacts Site")
        scan = ScanResult(
            project_id=proj.id,
            scan_id=str(uuid.uuid4()),
            page_id=None,
            status="completed",
        )
        db.add(scan)
        db.commit()
        db.refresh(scan)

        # Create a manifest with evidence items pointing to local files
        abs_path = os.path.abspath(__file__)
        manifest = {
            "evidence": [
                {"uri": abs_path, "label": "abs"},
                {"uri": f"file://{abs_path}", "label": "file"},
            ]
        }
        write_scan_manifest_and_update(db, scan, manifest)
        email = user.email

    # Act: fetch manifest with signing/inlining
    res = client.get(
        f"/api/v1/projects/{proj.id}/scans/{scan.scan_id}/manifest",
        headers=_auth_header_for(email),
        params={"ttl_seconds": 60},
    )

    # Assert
    assert res.status_code == 200, res.text
    out = res.json()
    assert isinstance(out.get("evidence"), list)
    assert len(out["evidence"]) == 2
    for item in out["evidence"]:
        assert "signed_url" in item
        assert "expires_at" in item
        assert str(item["signed_url"]).startswith("file://")


def test_get_asset_signed_url_local():
    # Arrange: user + project + crawled_page + page asset
    with TestingSessionLocal() as db:
        user = _make_user(db, email="assetuser@example.com")
        proj = project_crud.create_project(db, user_id=user.id, name="Asset Site")
        page = CrawledPage(
            project_id=proj.id,
            url="https://example.com",
            url_checksum=(__import__("hashlib").sha1(b"https://example.com").hexdigest()),
            http_status=200,
        )
        db.add(page)
        db.commit()
        db.refresh(page)

        asset = store_page_asset(
            db,
            project_id=proj.id,
            page_id=page.id,
            asset_type="screenshot",
            data=b"fake image bytes",
            content_type="image/png",
        )
        email = user.email

    # Act
    res = client.get(
        f"/api/v1/projects/{proj.id}/assets/{asset.id}/signed-url",
        headers=_auth_header_for(email),
        params={"ttl_seconds": 60},
    )

    # Assert
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload.get("project_id") == proj.id
    assert payload.get("asset_id") == asset.id
    assert str(payload.get("signed_url", "")).startswith("file://")
    assert isinstance(payload.get("expires_at"), str)


def test_signed_urls_generate_for_file_and_abs():
    # Absolute path
    abs_path = os.path.abspath(__file__)
    url, exp = generate_signed_url(abs_path, ttl_seconds=30)
    assert url.startswith("file://")
    assert isinstance(exp, str)

    # file:// path
    url2, exp2 = generate_signed_url(f"file://{abs_path}", ttl_seconds=9999)  # capped at 300
    assert url2.startswith("file://")
    assert isinstance(exp2, str)
