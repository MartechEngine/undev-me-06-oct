from decimal import Decimal
from uuid import uuid4

import types

from app.db.session import SessionLocal, engine
from app.db.base import Base  # registers all models
from app.auth import actions
from app.crud.credit import add_ledger_entry, get_credit_balance
from app.crud import project as project_crud

# Workers under test
from app.worker.crawl import fetch_crawl as _fetch_crawl
from app.worker.pagespeed import fetch_pagespeed as _fetch_pagespeed


def test_sse_smoke_crawl_scan_events_and_manifest(monkeypatch):
    # Ensure schema exists for this ephemeral test DB
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        unique_email = f"crawl-sse-{uuid4().hex[:8]}@example.com"
        user = actions.get_user_by_email(db, email=unique_email)
        if not user:
            user = actions.create_user(
                db,
                user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email=unique_email, password="secret"),
            )
        # Seed credits
        start_bal = get_credit_balance(db, user_id=user.id)
        add_ledger_entry(db, user_id=user.id, amount=Decimal(50), transaction_type="bonus", description="seed")
        proj_id = project_crud.create_project(db, user_id=user.id, name="Crawl-SSE").id

        # Capture SSE publish events by monkeypatching the symbol imported in the worker module
        events = []

        def _capture_publish_scan_update(*, project_id: int, scan_id: str, payload: dict):
            events.append({"project_id": project_id, "scan_id": scan_id, **payload})

        monkeypatch.setattr(
            __import__("app.worker.crawl", fromlist=["publish_scan_update"]),
            "publish_scan_update",
            _capture_publish_scan_update,
            raising=True,
        )

        # Execute with scan management on
        scan_id = f"scan-{uuid4().hex[:8]}"
        out = _fetch_crawl.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-crawl-sse",
            url="https://example.com/",
            depth=1,
            force_refresh=False,
            purpose="sse-smoke",
            idempotency_key=f"sse:{scan_id}",
            scan_id=scan_id,
        )

        # Assert some events were emitted (running/progress/completed)
        assert len(events) >= 2
        kinds = {e.get("type") for e in events}
        assert "scan_status" in kinds or "scan_progress" in kinds
        # Check a completed status was sent
        completed = [e for e in events if e.get("type") == "scan_status" and e.get("status") == "completed"]
        assert completed, f"expected completed status event, saw: {events}"

        # Manifest URI should be present
        assert out.get("manifest_uri"), "expected manifest_uri in worker output"
        # External payload source uri should be present
        assert out.get("source_uri"), "expected source_uri in worker output"

        # Balance unchanged when not forcing refresh and cache is used/created; ensure no crash path
        bal_after = get_credit_balance(db, user_id=user.id)
        assert bal_after >= start_bal  # no strict debit assertion in smoke


def test_sse_smoke_psi_scan_events_and_manifest(monkeypatch):
    # Ensure schema exists for this ephemeral test DB
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        unique_email = f"psi-sse-{uuid4().hex[:8]}@example.com"
        user = actions.get_user_by_email(db, email=unique_email)
        if not user:
            user = actions.create_user(
                db,
                user=__import__("app.schemas.user", fromlist=["UserCreate"]).UserCreate(email=unique_email, password="secret"),
            )
        # Seed credits
        start_bal = get_credit_balance(db, user_id=user.id)
        add_ledger_entry(db, user_id=user.id, amount=Decimal(50), transaction_type="bonus", description="seed")
        proj_id = project_crud.create_project(db, user_id=user.id, name="PSI-SSE").id

        # Capture SSE publish events by monkeypatching the symbol imported in the worker module
        events = []

        def _capture_publish_scan_update(*, project_id: int, scan_id: str, payload: dict):
            events.append({"project_id": project_id, "scan_id": scan_id, **payload})

        monkeypatch.setattr(
            __import__("app.worker.pagespeed", fromlist=["publish_scan_update"]),
            "publish_scan_update",
            _capture_publish_scan_update,
            raising=True,
        )

        # Execute with scan management on
        scan_id = f"scan-{uuid4().hex[:8]}"
        out = _fetch_pagespeed.run(
            user_email=user.email,
            project_id=proj_id,
            envelope_id="env-psi-sse",
            url="https://example.com/",
            strategy="desktop",
            force_refresh=False,
            purpose="sse-smoke",
            idempotency_key=f"sse:{scan_id}",
            scan_id=scan_id,
        )

        # Assert some events were emitted (running/progress/completed)
        assert len(events) >= 2
        kinds = {e.get("type") for e in events}
        assert "scan_status" in kinds or "scan_progress" in kinds
        # Check a completed status was sent
        completed = [e for e in events if e.get("type") == "scan_status" and e.get("status") == "completed"]
        assert completed, f"expected completed status event, saw: {events}"

        # Manifest URI should be present
        assert out.get("manifest_uri"), "expected manifest_uri in worker output"
        # External payload source uri should be present
        assert out.get("source_uri"), "expected source_uri in worker output"

        bal_after = get_credit_balance(db, user_id=user.id)
        assert bal_after >= start_bal  # smoke only
