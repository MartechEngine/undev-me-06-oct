from __future__ import annotations

import os
from tempfile import TemporaryDirectory
from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services import data_banks
from app.services.rate_limit import RateLimitExceeded


def test_read_json_from_uri_hardens_local_paths(monkeypatch: pytest.MonkeyPatch):
    # Limit allowed base to a temporary directory
    with TemporaryDirectory() as tmp:
        monkeypatch.setattr(data_banks.settings, "LOCAL_STORAGE_DIR", tmp, raising=True)

        # Create a file outside allowed base (e.g., /etc/hosts) and try to read it
        # Expect PermissionError due to path hardening
        forbidden = "/etc/hosts"
        if os.name == "nt":
            # On Windows runner, pick a typical system path
            forbidden = "C:/Windows/System32/drivers/etc/hosts"

        with pytest.raises((PermissionError, FileNotFoundError)):
            # FileNotFoundError is acceptable on Windows CI where path may not exist
            data_banks.read_json_from_uri(forbidden)


def test_gateway_rate_limit_returns_429(monkeypatch: pytest.MonkeyPatch, client: TestClient, created_project_id: int, normal_user_token_headers: Dict[str, str]):
    # Force rate limiter to raise
    monkeypatch.setattr("app.api.v1.endpoints.gateway.rate_limit.enforce", lambda provider: (_ for _ in ()).throw(RateLimitExceeded("test")))

    # Allowlist checks should be skipped due to early RL failure; but to be safe, allow them
    monkeypatch.setattr("app.api.v1.endpoints.gateway.registry.is_provider_allowed", lambda p: True)
    monkeypatch.setattr("app.api.v1.endpoints.gateway.registry.is_endpoint_allowed", lambda p, e: True)

    payload = {
        "project_id": created_project_id,
        "envelope_id": "env-1",
        "params": {"q": "example"},
        "purpose": "test",
        "idempotency_key": "key-1",
        "force_refresh": False,
    }

    resp = client.post(
        "/api/v1/gateway/providers/psi/psi",
        headers=normal_user_token_headers,
        json=payload,
    )
    assert resp.status_code == 429, resp.text


def test_gateway_provider_allowlist_rejects_unsupported(monkeypatch: pytest.MonkeyPatch, client: TestClient, created_project_id: int, normal_user_token_headers: Dict[str, str]):
    # Ensure RL does not interfere
    monkeypatch.setattr("app.api.v1.endpoints.gateway.rate_limit.enforce", lambda provider: None)
    # Simulate unsupported provider/endpoint
    monkeypatch.setattr("app.api.v1.endpoints.gateway.registry.is_provider_allowed", lambda p: False)
    monkeypatch.setattr("app.api.v1.endpoints.gateway.registry.is_endpoint_allowed", lambda p, e: False)

    payload = {
        "project_id": created_project_id,
        "envelope_id": "env-1",
        "params": {"q": "example"},
        "purpose": "test",
        "idempotency_key": "key-1",
        "force_refresh": False,
    }

    resp = client.post(
        "/api/v1/gateway/providers/not-a-provider/not-an-endpoint",
        headers=normal_user_token_headers,
        json=payload,
    )
    assert resp.status_code == 400, resp.text
