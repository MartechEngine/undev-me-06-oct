from decimal import Decimal

from app.db.session import SessionLocal, engine
from app.db.base import Base  # registers all models
from app.auth import actions
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud
from app.worker.pagespeed import fetch_pagespeed


def test_pagespeed_task_force_refresh_and_cache_reuse():
    # Ensure schema exists for this ephemeral test DB
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = actions.get_user_by_email(db, email="psi@example.com")
        if not user:
            user = actions.create_user(
                db,
                user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email="psi@example.com", password="secret"),
            )
        # Baseline + seed credits (be resilient to any pre-existing ledger entries)
        start_bal = get_credit_balance(db, user_id=user.id)
        add_ledger_entry(db, user_id=user.id, amount=Decimal(100), transaction_type="bonus", description="seed")
        proj_id = project_crud.create_project(db, user_id=user.id, name="PSI").id

        # First fetch with force_refresh -> should hit provider and consume credits
        out1 = fetch_pagespeed.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-psi-1",
            url="https://example.com/",
            strategy="desktop",
            force_refresh=True,
        )
        assert out1["ttl"].get("x-cache-source") == "provider"
        assert out1["payload"]
        bal1 = get_credit_balance(db, user_id=user.id)
        # We don't assert exact units; just ensure balance dropped from the seeded baseline
        assert bal1 < (start_bal + Decimal("100"))

        # Second fetch without force -> should use cache, no additional debit
        out2 = fetch_pagespeed.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-psi-1",
            url="https://example.com/",
            strategy="desktop",
            force_refresh=False,
        )
        assert out2["ttl"].get("x-cache-source") in ("cache", "cache-stale")
        bal2 = get_credit_balance(db, user_id=user.id)
        assert bal2 == bal1

        # Third fetch with force -> provider again, consumes more credits
        out3 = fetch_pagespeed.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-psi-1",
            url="https://example.com/",
            strategy="desktop",
            force_refresh=True,
        )
        assert out3["ttl"].get("x-cache-source") == "provider"
        bal3 = get_credit_balance(db, user_id=user.id)
        assert bal3 < bal2
