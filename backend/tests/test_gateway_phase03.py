import os
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints import gateway as gateway_router
from app.auth import actions, security
from app.core import dependencies as core_deps
from app.db.base import Base
from app.crud.credit import add_ledger_entry, get_credit_balance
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
app.include_router(gateway_router.router, prefix="/api/v1/gateway", tags=["gateway"])


def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override core get_db to use testing DB
app.dependency_overrides[core_deps.get_db] = get_test_db


def _make_user(db: Session, email: str = "gw@example.com", password: str = "secret"):
    existing = actions.get_user_by_email(db, email=email)
    if existing:
        return existing
    return actions.create_user(
        db,
        user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email=email, password=password),
    )


def _auth_header_for(email: str) -> dict:
    token = security.create_access_token(subject=email)
    return {"Authorization": f"Bearer {token}"}


def _create_project_for(db: Session, user) -> int:
    proj = project_crud.create_project(db, user_id=user.id, name="Gateway Project")
    return proj.id


client = TestClient(app, raise_server_exceptions=False)


def test_gateway_cache_miss_then_hit_skips_budget_on_hit():
    # Arrange: user with 100 credits and an owned project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="gwuser@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user)
        email = user.email

    base_url = "/api/v1/gateway/providers/mock/search"
    body = {
        "project_id": project_id,
        "envelope_id": "env-gw-1",
        "params": {"q": "abc"},
    }

    # First call → cache miss → provider source → budget reserve+commit of 10
    r1 = client.post(base_url, json=body, headers=_auth_header_for(email))
    assert r1.status_code == 200, r1.text
    data1 = r1.json()
    assert data1["ttl"].get("x-cache-source") == "provider"
    assert data1["payload"]["ok"] is True
    # TTL headers should be present on provider fetch
    assert "x-ttl-expires-at" in data1["ttl"]
    assert data1["ttl"]["x-ttl-expires-at"].endswith("+00:00")
    assert int(data1["ttl"]["x-ttl-remaining-seconds"]) > 0

    # Balance should be 90 after commit of 10
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal = get_credit_balance(db, user_id=user.id)
        assert bal == Decimal("90")

    # Second call with same params → cache hit → no additional credit consumption
    r2 = client.post(base_url, json=body, headers=_auth_header_for(email))
    assert r2.status_code == 200, r2.text
    data2 = r2.json()
    assert data2["ttl"].get("x-cache-source") in ("cache", "cache-stale")
    # TTL headers should be present on cache hit
    assert "x-ttl-expires-at" in data2["ttl"]
    assert data2["ttl"]["x-ttl-expires-at"].endswith("+00:00")
    assert int(data2["ttl"].get("x-ttl-remaining-seconds", "0")) >= 0

    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal2 = get_credit_balance(db, user_id=user.id)
        assert bal2 == Decimal("90"), "Cache hit should not consume additional credits"


def test_gateway_provider_failure_refunds_and_raises():
    # Arrange: user with 50 credits and project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="gwfail@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(50), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user)
        email = user.email

    # Endpoint 'fail' triggers exception in MockAdapter.call
    r = client.post(
        "/api/v1/gateway/providers/mock/fail",
        json={"project_id": project_id, "envelope_id": "env-gw-err", "params": {"q": "x"}},
        headers=_auth_header_for(email),
    )
    assert r.status_code == 500

    # Balance should remain unchanged due to refund
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal = get_credit_balance(db, user_id=user.id)
        assert bal == Decimal("50")
