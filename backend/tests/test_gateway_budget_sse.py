from __future__ import annotations

import json
import os
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Any, Dict, List, Tuple

import pytest
from sqlalchemy.orm import Session

from app.services import gateway_service
from app.services.gateway_service import call_provider_internal
from app.models.user import User


class _FakeAdapter:
    def __init__(self, *, estimate_value: int, call_payload: Dict[str, Any]):
        self._estimate_value = int(estimate_value)
        self._call_payload = dict(call_payload)

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        return self._estimate_value

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        return dict(self._call_payload)


@pytest.fixture
def fake_user(mocker) -> User:
    # Minimal user object with id
    return mocker.Mock(spec=User, id=123)


@pytest.fixture
def fake_db(mocker) -> Session:
    return mocker.Mock(spec=Session)


def _row_with_uri(uri: str):
    return SimpleNamespace(gcs_uri=uri)


def _fake_get_or_fetch(tmpdir: str, fetcher) -> Tuple[Any, Dict[str, str]]:
    """Invoke fetcher (so credit commit/refund and publish happen), persist payload to tmp file, and return a row stub.
    """
    payload = fetcher() or {}
    path = os.path.join(tmpdir, "payload.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    return _row_with_uri(path), {"x-cache-source": "provider"}


def test_call_provider_internal_commits_and_publishes_budget(monkeypatch: pytest.MonkeyPatch, fake_db: Session, fake_user: User):
    calls: List[Dict[str, Any]] = []

    # Allow provider/endpoint and bypass RL
    monkeypatch.setattr("app.services.adapters.registry.is_provider_allowed", lambda p: True)
    monkeypatch.setattr("app.services.adapters.registry.is_endpoint_allowed", lambda p, e: True)
    monkeypatch.setattr("app.services.gateway_service.rl_enforce", lambda provider: None)

    # Fake adapter returns {} (no reuse) and estimate 7
    monkeypatch.setattr(
        "app.services.gateway_service.get_adapter",
        lambda provider: _FakeAdapter(estimate_value=7, call_payload={"ok": True}),
    )

    # Track reservations and publish events
    class _Res:  # minimal reservation/ledger record
        def __init__(self, key: str, reserved: int, committed: int = 0, refunded: int = 0, status: str = "active"):
            self.reservation_key = key
            self.reserved_amount = reserved
            self.committed_amount = committed
            self.refunded_amount = refunded
            self.status = status
            self.meta = {"project_id": 42, "envelope_id": "env-1"}

    # Patch symbols as imported inside gateway_service (not the CRUD module),
    # otherwise the bound names won't be affected.
    monkeypatch.setattr(
        "app.services.gateway_service.create_reservation",
        lambda db, user_id, reservation_key, reserved_amount, ttl_seconds, meta: _Res(reservation_key, reserved_amount, 0, 0, "active"),
    )
    monkeypatch.setattr(
        "app.services.gateway_service.commit_reservation",
        lambda db, user_id, reservation_key, amount: _Res(reservation_key, amount, amount, 0, "committed"),
    )

    def _capture_publish(**kw):
        calls.append(kw)
        return None

    # Patch the function as imported in gateway_service so our capture is invoked
    monkeypatch.setattr("app.services.gateway_service.publish_budget_update", _capture_publish)
    # Also patch the source module for redundancy in case of re-imports
    monkeypatch.setattr("app.services.budgets_events.publish_budget_update", _capture_publish)

    with TemporaryDirectory() as tmp:
        # Ensure local storage reads are constrained to our tmp
        monkeypatch.setattr("app.services.data_banks.settings.LOCAL_STORAGE_DIR", tmp, raising=True)
        # Patch get_or_fetch to call fetcher and write payload to tmp as JSON
        monkeypatch.setattr(
            "app.services.gateway_service.get_or_fetch_external_api_payload",
            lambda db, provider, endpoint, params, fetcher, force_refresh=False: _fake_get_or_fetch(tmp, fetcher),
        )

        payload, headers, uri, rkey = call_provider_internal(
            fake_db,
            current_user=fake_user,
            provider="psi",
            endpoint="psi",
            project_id=42,
            envelope_id="env-1",
            params={"url": "https://example.com"},
            purpose="test",
        )

    # Verify publish was called once with commit status and fields
    assert calls, "publish_budget_update was not called"
    event = calls[-1]
    assert event["project_id"] == 42
    assert event["envelope_id"] == "env-1"
    p = event["payload"]
    assert p["reserved"] == 7
    assert p["committed"] == 7
    assert p["refunded"] == 0
    assert p["saved"] == 0
    assert p["status"] in ("committed", "active")


def test_call_provider_internal_refunds_and_publishes_budget(monkeypatch: pytest.MonkeyPatch, fake_db: Session, fake_user: User):
    calls: List[Dict[str, Any]] = []

    # Allow provider/endpoint and bypass RL
    monkeypatch.setattr("app.services.adapters.registry.is_provider_allowed", lambda p: True)
    monkeypatch.setattr("app.services.adapters.registry.is_endpoint_allowed", lambda p, e: True)
    monkeypatch.setattr("app.services.gateway_service.rl_enforce", lambda provider: None)

    # Fake adapter signals reuse (not modified)
    monkeypatch.setattr(
        "app.services.gateway_service.get_adapter",
        lambda provider: _FakeAdapter(estimate_value=5, call_payload={"_reuse_cached_row": True, "reuse_source": "provider-not-modified"}),
    )

    class _Res:
        def __init__(self, key: str, reserved: int, committed: int = 0, refunded: int = 0, status: str = "active"):
            self.reservation_key = key
            self.reserved_amount = reserved
            self.committed_amount = committed
            self.refunded_amount = refunded
            self.status = status
            self.meta = {"project_id": 99, "envelope_id": "env-2"}

    monkeypatch.setattr(
        "app.services.gateway_service.create_reservation",
        lambda db, user_id, reservation_key, reserved_amount, ttl_seconds, meta: _Res(reservation_key, reserved_amount, 0, 0, "active"),
    )
    monkeypatch.setattr(
        "app.services.gateway_service.refund_reservation",
        lambda db, user_id, reservation_key, amount: _Res(reservation_key, 5, 0, 5, "refunded"),
    )

    def _capture_publish(**kw):
        calls.append(kw)
        return None

    # Patch the function as imported in gateway_service so our capture is invoked
    monkeypatch.setattr("app.services.gateway_service.publish_budget_update", _capture_publish)
    # Also patch the source module for redundancy in case of re-imports
    monkeypatch.setattr("app.services.budgets_events.publish_budget_update", _capture_publish)

    with TemporaryDirectory() as tmp:
        monkeypatch.setattr("app.services.data_banks.settings.LOCAL_STORAGE_DIR", tmp, raising=True)
        monkeypatch.setattr(
            "app.services.gateway_service.get_or_fetch_external_api_payload",
            lambda db, provider, endpoint, params, fetcher, force_refresh=False: _fake_get_or_fetch(tmp, fetcher),
        )

        payload, headers, uri, rkey = call_provider_internal(
            fake_db,
            current_user=fake_user,
            provider="psi",
            endpoint="psi",
            project_id=99,
            envelope_id="env-2",
            params={"url": "https://example.com/x"},
            purpose="test-refund",
            force_refresh=True,
        )

    # Expect a refund publish event
    assert calls, "publish_budget_update was not called"
    event = calls[-1]
    assert event["project_id"] == 99
    assert event["envelope_id"] == "env-2"
    p = event["payload"]
    assert p["reserved"] == 5
    assert p["committed"] in (0, 0)
    assert p["refunded"] == 5
    assert p["saved"] >= 0
    assert p["status"] in ("refunded", "active")
