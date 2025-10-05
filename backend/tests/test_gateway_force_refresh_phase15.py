import os
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.api.v1.endpoints import gateway as gateway_router
from app.auth import actions, security
from app.core import dependencies as core_deps
from app.db.base import Base
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud


# --- Test app and DB setup ---
# Use /tmp inside container to avoid bind-mount locking issues on Windows
if os.name == "nt":
    try:
        os.makedirs(r"C:\\tmp", exist_ok=True)
    except Exception:
        pass

DB_PATH = "/tmp/test_phase15_force_refresh_gateway.db"
try:
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
except FileNotFoundError:
    pass

engine = create_engine(
    "sqlite:////tmp/test_phase15_force_refresh_gateway.db",
    connect_args={"check_same_thread": False},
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


def _make_user(db: Session, email: str = "gw-ff@example.com", password: str = "secret"):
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
    proj = project_crud.create_project(db, user_id=user.id, name="Gateway Force Refresh Project")
    return proj.id


client = TestClient(app, raise_server_exceptions=False)


def test_gateway_force_refresh_reconsumes_budget_and_hits_provider():
    # Arrange: user with 100 credits and an owned project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="gw-ff-user@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user)
        email = user.email

    base_url = "/api/v1/gateway/providers/mock/search"
    body = {
        "project_id": project_id,
        "envelope_id": "env-gw-ff-1",
        "params": {"q": "abc"},
    }

    # First call → cache miss → provider source → budget reserve+commit of 10
    r1 = client.post(base_url, json=body, headers=_auth_header_for(email))
    assert r1.status_code == 200, r1.text
    data1 = r1.json()
    assert data1["ttl"].get("x-cache-source") == "provider"

    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal1 = get_credit_balance(db, user_id=user.id)
        assert bal1 == Decimal("90")

    # Second call → cache hit → no additional credit consumption
    r2 = client.post(base_url, json=body, headers=_auth_header_for(email))
    assert r2.status_code == 200, r2.text
    data2 = r2.json()
    assert data2["ttl"].get("x-cache-source") in ("cache", "cache-stale")

    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal2 = get_credit_balance(db, user_id=user.id)
        assert bal2 == Decimal("90")

    # Third call with force_refresh=True → should bypass cache and re-consume credits
    r3 = client.post(base_url, json={**body, "force_refresh": True}, headers=_auth_header_for(email))
    assert r3.status_code == 200, r3.text
    data3 = r3.json()
    # Expect provider source on forced refresh
    assert data3["ttl"].get("x-cache-source") == "provider"

    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal3 = get_credit_balance(db, user_id=user.id)
        # Another 10 consumed → 80 remaining
        assert bal3 == Decimal("80")
