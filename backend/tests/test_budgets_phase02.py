from decimal import Decimal
import os
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints import budgets as budgets_router
from app.auth import actions, security
from app.core import dependencies as core_deps
from app.db.base import Base
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud
from app.services import budgets_events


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
app.include_router(budgets_router.router, prefix="/api/v1/budgets", tags=["budgets"])


def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override core get_db to use testing DB
app.dependency_overrides[core_deps.get_db] = get_test_db


def _make_user(db: Session, email: str = "test@example.com", password: str = "secret"):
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
    proj = project_crud.create_project(db, user_id=user.id, name="Test Project")
    return proj.id


client = TestClient(app)


def test_budgets_reserve_commit_refund_flow():
    # Arrange: user with 100 credits and an owned project
    with TestingSessionLocal() as db:
        user = _make_user(db, email="budgetflow@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user)
        email = user.email

    # Reserve 60 credits for envelope
    reserve_payload = {
        "project_id": project_id,
        "envelope_id": "env-1",
        "estimated_credits": 60,
        "ttl_seconds": 300,
    }
    r = client.post("/api/v1/budgets/reserve", json=reserve_payload, headers=_auth_header_for(email))
    assert r.status_code == 200, r.text
    data = r.json()
    env = data["envelope"]
    assert env["reserved"] == 60
    assert env["status"] == "active"
    # reservation does not change balance
    assert Decimal(str(data["balance"])) == Decimal("100")

    reservation_key = env["reservation_key"]

    # Commit 40
    c = client.post(
        "/api/v1/budgets/commit",
        json={"reservation_key": reservation_key, "actual_credits": 40},
        headers=_auth_header_for(email),
    )
    assert c.status_code == 200, c.text
    bal_after_commit = Decimal(str(c.json()["balance"]))
    assert bal_after_commit == Decimal("60")

    # Refund remaining (20)
    f = client.post(
        "/api/v1/budgets/refund",
        json={"reservation_key": reservation_key},
        headers=_auth_header_for(email),
    )
    assert f.status_code == 200, f.text
    bal_after_refund = Decimal(str(f.json()["balance"]))
    assert bal_after_refund == Decimal("80")

    # DB verification of final balance
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal = get_credit_balance(db, user_id=user.id)
        assert bal == Decimal("80")


def test_budgets_rbac_requires_owned_project():
    # Arrange: project belongs to A; B tries to reserve -> 404
    with TestingSessionLocal() as db:
        user_a = _make_user(db, email="owner@example.com")
        add_ledger_entry(db, user_id=user_a.id, amount=Decimal(50), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user_a)
        user_b = _make_user(db, email="intruder@example.com")

    res = client.post(
        "/api/v1/budgets/reserve",
        json={
            "project_id": project_id,
            "envelope_id": "env-unauthorized",
            "estimated_credits": 10,
        },
        headers=_auth_header_for("intruder@example.com"),
    )
    assert res.status_code == 404, res.text
    assert res.json().get("detail") == "Project not found"


def test_sse_publish_noop_in_dev_mode(monkeypatch):
    # Arrange: simulate Redis publish failing; ensure endpoint still succeeds in DEV_MODE
    with TestingSessionLocal() as db:
        user = _make_user(db, email="sse@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(20), transaction_type="bonus", description="seed")
        project_id = _create_project_for(db, user)
        email = user.email

    def _raise():
        raise RuntimeError("redis not available")

    # Force _get_publisher() to raise to simulate connection failure on publish
    monkeypatch.setattr(budgets_events, "_get_publisher", _raise)

    r = client.post(
        "/api/v1/budgets/reserve",
        json={
            "project_id": project_id,
            "envelope_id": "env-sse",
            "estimated_credits": 5,
        },
        headers=_auth_header_for(email),
    )
    # Should still succeed (publish is no-op in DEV_MODE)
    assert r.status_code == 200, r.text
    assert r.json()["envelope"]["reserved"] == 5
