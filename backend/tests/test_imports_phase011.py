import time
from io import BytesIO
import sys
import types
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints import imports as imports_router
from app.core import dependencies as core_deps
from app.db.base import Base
from app.auth import actions, security
from app.crud import project as project_crud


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
app.include_router(imports_router.router, prefix="/api/v1", tags=["imports"]) 


def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override core get_db to use testing DB
app.dependency_overrides[core_deps.get_db] = get_test_db


def _make_user(db: Session, email: str = "importer@example.com", password: str = "secret"):
    existing = actions.get_user_by_email(db, email=email)
    if existing:
        return existing
    UserCreate = __import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate
    return actions.create_user(db, user=UserCreate(email=email, password=password))


def _auth_header_for(email: str) -> dict:
    token = security.create_access_token(subject=email)
    return {"Authorization": f"Bearer {token}"}


client = TestClient(app)


def _wait_for_completion(job_id: str, *, email: str, timeout_s: float = 5.0):
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        r = client.get(f"/api/v1/imports/{job_id}", headers=_auth_header_for(email))
        if r.status_code != 200:
            time.sleep(0.05)
            continue
        data = r.json()
        last = data
        if data.get("state") == "completed":
            return data
        time.sleep(0.1)
    return last


def test_backlinks_import_queue_and_poll():
    # Arrange: user + project
    with TestingSessionLocal() as db:
        user = _make_user(db)
        proj = project_crud.create_project(db, user_id=user.id, name="My Site")
        email = user.email

    # Act: queue import with small CSV file
    content = b"url,anchor\nhttps://example.com,Example\n"
    files = {"file": ("backlinks.csv", BytesIO(content), "text/csv")}
    res = client.post(f"/api/v1/projects/{proj.id}/imports/backlinks.csv", files=files, headers=_auth_header_for(email))

    # Assert 202 accepted
    assert res.status_code == 202, res.text
    job_id = res.json()["job_id"]
    assert job_id.startswith("imp_")

    # Poll status
    data = _wait_for_completion(job_id, email=email)
    assert data is not None
    assert data.get("project_id") == proj.id
    assert data.get("type") == "backlinks"
    assert data.get("state") in {"parsing", "validating", "batch_upserting", "completed"}


def test_celery_not_enqueued_when_simulating(monkeypatch):
    # Arrange: ensure simulation mode is ON
    monkeypatch.setattr(imports_router.settings, "IMPORTS_SIMULATE_IN_APP", True, raising=False)

    # Provide a dummy Celery task module; if enqueue happens, it will flip a flag
    class DummyTask:
        called = False

        def delay(self, **kwargs):
            DummyTask.called = True

    dummy_module = types.SimpleNamespace(process_import_csv=DummyTask())
    monkeypatch.setitem(sys.modules, "app.worker.imports", dummy_module)

    # Arrange: user + project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="importer3@example.com")
        proj = project_crud.create_project(db, user_id=user.id, name="No Celery Site")
        email = user.email

    # Act: queue import
    content = b"url,anchor\nhttps://example.com,Example\n"
    files = {"file": ("backlinks.csv", BytesIO(content), "text/csv")}
    res = client.post(f"/api/v1/projects/{proj.id}/imports/backlinks.csv", files=files, headers=_auth_header_for(email))

    # Assert: accepted and Celery was NOT enqueued (delay not called)
    assert res.status_code == 202, res.text
    assert DummyTask.called is False


def test_keywords_import_queue_and_poll():
    # Arrange: user + project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="importer2@example.com")
        proj = project_crud.create_project(db, user_id=user.id, name="Keywords Site")
        email = user.email

    # Act: queue import with small CSV file
    content = b"keyword,volume\nwidget,1000\n"
    files = {"file": ("keywords.csv", BytesIO(content), "text/csv")}
    res = client.post(f"/api/v1/projects/{proj.id}/imports/keywords.csv", files=files, headers=_auth_header_for(email))

    # Assert 202 accepted
    assert res.status_code == 202, res.text
    job_id = res.json()["job_id"]
    assert job_id.startswith("imp_")

    # Poll status
    data = _wait_for_completion(job_id, email=email)
    assert data is not None
    assert data.get("project_id") == proj.id
    assert data.get("type") == "keywords"
    assert data.get("state") in {"parsing", "validating", "batch_upserting", "completed"}
