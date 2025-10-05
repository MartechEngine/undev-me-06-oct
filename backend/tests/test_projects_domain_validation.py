from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timezone


def test_domain_validation_and_settings_flow(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    project_id = created_project_id

    # Kick off domain validation with normalization and method override
    payload = {"primary_domain": "Example.COM", "method": "dns"}
    r = client.post(f"/api/v1/projects/{project_id}/validate-domain", json=payload, headers=normal_user_token_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["project_id"] == project_id
    assert data["primary_domain"] == "example.com"
    assert data["method"] in ("dns", "auto")  # service canonicalizes unknowns to auto
    assert data["status"] == "queued"

    # Fetch latest validation result
    r2 = client.get(f"/api/v1/projects/{project_id}/domain-validation/latest", headers=normal_user_token_headers)
    assert r2.status_code == 200, r2.text
    latest = r2.json()
    assert latest["project_id"] == project_id
    assert latest["primary_domain"] == "example.com"
    assert latest["status"] == "queued"

    # Project settings GET should return empty dict by default
    r3 = client.get(f"/api/v1/projects/{project_id}/settings", headers=normal_user_token_headers)
    assert r3.status_code == 200
    settings = r3.json()
    assert settings["project_id"] == project_id
    assert isinstance(settings["settings"], dict)
    assert settings["settings"] == {}

    # PATCH settings merges and returns stored blob
    r4 = client.patch(
        f"/api/v1/projects/{project_id}/settings",
        json={"settings": {"crawl_depth": 2, "notify_on_complete": True}},
        headers=normal_user_token_headers,
    )
    assert r4.status_code == 200, r4.text
    updated = r4.json()
    assert updated["project_id"] == project_id
    assert updated["settings"]["crawl_depth"] == 2
    assert updated["settings"]["notify_on_complete"] is True
