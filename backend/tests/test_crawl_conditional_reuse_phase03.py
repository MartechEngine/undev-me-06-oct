from decimal import Decimal
from uuid import uuid4

from app.db.session import SessionLocal, engine
from app.db.base import Base  # registers all models
from app.auth import actions
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud
from app.worker.crawl import fetch_crawl


def test_crawl_force_refresh_conditional_reuse_refund():
    # Ensure schema exists for this ephemeral test DB
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        unique_email = f"crawl-cond-{uuid4().hex[:8]}@example.com"
        user = actions.get_user_by_email(db, email=unique_email)
        if not user:
            user = actions.create_user(
                db,
                user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email=unique_email, password="secret"),
            )
        # Baseline + seed credits
        start_bal = get_credit_balance(db, user_id=user.id)
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        proj_id = project_crud.create_project(db, user_id=user.id, name="Crawl Cond").id

        # First fetch with force_refresh + scan_id -> provider, consumes credits and creates a ScanResult
        out1 = fetch_crawl.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-crawl-cond-1",
            url="https://example.com/",
            depth=1,
            force_refresh=True,
            scan_id=f"scan-{uuid4().hex[:8]}",
        )
        assert out1["ttl"].get("x-cache-source") == "provider"
        bal1 = get_credit_balance(db, user_id=user.id)
        assert bal1 < (start_bal + Decimal("100"))

        # Second fetch with force_refresh again (no scan id needed). Now that a prior scan exists for the project
        # and prior payload exists for same params, worker enables conditional; gateway should refund reservation (not-modified)
        out2 = fetch_crawl.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-crawl-cond-1",
            url="https://example.com/",
            depth=1,
            force_refresh=True,
        )
        # Expect conditional reuse path to set a non-provider cache source header
        src2 = out2["ttl"].get("x-cache-source")
        assert src2 in ("provider-not-modified", "provider-conditional", "provider-reused", "provider-not-modified")
        bal2 = get_credit_balance(db, user_id=user.id)
        # Balance should remain unchanged due to refund on not-modified
        assert bal2 == bal1
