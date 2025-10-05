import os
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.auth import actions
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud
from app.services.gateway_service import call_provider_internal


# --- Test DB setup ---
# Use in-memory SQLite with StaticPool to avoid filesystem I/O inside containers
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def test_internal_gateway_force_refresh_and_cache_reuse():
    with TestingSessionLocal() as db:
        user = actions.get_user_by_email(db, email="orch@example.com")
        if not user:
            user = actions.create_user(
                db,
                user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email="orch@example.com", password="secret"),
            )
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        proj_id = project_crud.create_project(db, user_id=user.id, name="ORCH").id

        # First provider fetch via internal gateway
        payload1, ttl1, uri1, rkey1 = call_provider_internal(
            db,
            current_user=user,
            provider="serp",
            endpoint="serp",
            project_id=proj_id,
            envelope_id="env-orch-1",
            params={"query": "orch test unique", "location_id": 2840, "device": "desktop"},
            force_refresh=True,
        )
        assert ttl1.get("x-cache-source") == "provider"
        assert payload1 and "ok" in payload1

        # Balance should be 80
        bal1 = get_credit_balance(db, user_id=user.id)
        assert bal1 == Decimal("80")

        # Second call without force -> cache reuse, no debit
        payload2, ttl2, uri2, rkey2 = call_provider_internal(
            db,
            current_user=user,
            provider="serp",
            endpoint="serp",
            project_id=proj_id,
            envelope_id="env-orch-1",
            params={"query": "orch test unique", "location_id": 2840, "device": "desktop"},
            force_refresh=False,
        )
        assert ttl2.get("x-cache-source") in ("cache", "cache-stale")
        bal2 = get_credit_balance(db, user_id=user.id)
        assert bal2 == Decimal("80")

        # Third call with force -> bypass and re-consume
        payload3, ttl3, uri3, rkey3 = call_provider_internal(
            db,
            current_user=user,
            provider="serp",
            endpoint="serp",
            project_id=proj_id,
            envelope_id="env-orch-1",
            params={"query": "orch test unique", "location_id": 2840, "device": "desktop"},
            force_refresh=True,
        )
        assert ttl3.get("x-cache-source") == "provider"
        bal3 = get_credit_balance(db, user_id=user.id)
        assert bal3 == Decimal("60")
