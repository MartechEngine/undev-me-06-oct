from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints import credits as credits_router
from app.auth import actions, security
from app.core import dependencies as core_deps
from app.db.base import Base
from app.models.user import User
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.models.credit import CreditLedger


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
app.include_router(credits_router.router, prefix="/api/v1/credits", tags=["credits"])

def get_test_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override core get_db to use testing DB
app.dependency_overrides[core_deps.get_db] = get_test_db


def _make_user(db: Session, email: str = "test@example.com", password: str = "secret") -> User:
    existing = actions.get_user_by_email(db, email=email)
    if existing:
        return existing
    return actions.create_user(db, user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email=email, password=password))


def _auth_header_for(email: str) -> dict:
    token = security.create_access_token(subject=email)
    return {"Authorization": f"Bearer {token}"}


client = TestClient(app)


def test_consume_success():
    # Arrange: create user with 100 credits
    with TestingSessionLocal() as db:
        user = _make_user(db)
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        email = user.email

    # Act: consume 40
    res = client.post("/api/v1/credits/consume", json={"amount": 40, "description": "test consume"}, headers=_auth_header_for(email))

    # Assert
    assert res.status_code == 200, res.text
    data = res.json()
    assert Decimal(str(data["balance"])) == Decimal("60")

    # Verify ledger reflects -40
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal = get_credit_balance(db, user_id=user.id)
        assert bal == Decimal("60")


def test_consume_blocked_by_reservation():
    # Arrange: balance 100, reserve 80, then try to consume 30 (available 20)
    with TestingSessionLocal() as db:
        user = _make_user(db, email="hold@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        email = user.email

    # Reserve 80
    rid = "resv-123"
    r = client.post(
        "/api/v1/credits/reserve",
        json={"reservation_key": rid, "amount": 80, "ttl_seconds": 300, "meta": {"t": "x"}},
        headers=_auth_header_for(email),
    )
    assert r.status_code == 200, r.text

    # Try to consume 30 -> should be blocked
    c = client.post(
        "/api/v1/credits/consume",
        json={"amount": 30, "description": "should fail"},
        headers=_auth_header_for(email),
    )
    assert c.status_code == 400, c.text
    assert c.json().get("detail") == "INSUFFICIENT_AVAILABLE_CREDITS"


def test_reserve_commit_refund_flow():
    # Arrange: balance 100
    with TestingSessionLocal() as db:
        user = _make_user(db, email="flow@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        email = user.email

    reservation_key = "flow-1"

    # Reserve 50
    r = client.post(
        "/api/v1/credits/reserve",
        json={"reservation_key": reservation_key, "amount": 50, "ttl_seconds": 900},
        headers=_auth_header_for(email),
    )
    assert r.status_code == 200, r.text
    resv = r.json()["reservation"]
    assert resv["reserved_amount"] == 50
    assert resv["status"] == "active"

    # Commit 30
    c = client.post(
        "/api/v1/credits/commit",
        json={"reservation_key": reservation_key, "amount": 30},
        headers=_auth_header_for(email),
    )
    assert c.status_code == 200, c.text
    bal_after_commit = Decimal(str(c.json()["balance"]))
    assert bal_after_commit == Decimal("70")

    # Refund remaining 20
    f = client.post(
        "/api/v1/credits/refund",
        json={"reservation_key": reservation_key},
        headers=_auth_header_for(email),
    )
    assert f.status_code == 200, f.text
    bal_after_refund = Decimal(str(f.json()["balance"]))
    assert bal_after_refund == Decimal("90")

    # DB verification
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email=email)
        bal = get_credit_balance(db, user_id=user.id)
        assert bal == Decimal("90")


def test_reserve_idempotent_same_key():
    with TestingSessionLocal() as db:
        user = _make_user(db, email="idem@example.com")
        add_ledger_entry(db, user_id=user.id, amount=Decimal(60), transaction_type="bonus", description="seed")
        email = user.email

    key = "idem-1"
    r1 = client.post(
        "/api/v1/credits/reserve",
        json={"reservation_key": key, "amount": 30},
        headers=_auth_header_for(email),
    )
    assert r1.status_code == 200
    r2 = client.post(
        "/api/v1/credits/reserve",
        json={"reservation_key": key, "amount": 30},
        headers=_auth_header_for(email),
    )
    assert r2.status_code == 200
    assert r1.json()["reservation"]["id"] == r2.json()["reservation"]["id"], "Should return same reservation on duplicate key"
