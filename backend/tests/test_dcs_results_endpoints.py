from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.crud import scan_result as scan_result_crud, scan_issue as scan_issue_crud
from app.schemas.dcs_results import Issue as IssueSchema, IssueSeverity, AffectedPage, IssueMetric
from app.models.external_api_payload import ExternalApiPayload
from app.models.scan_issue import ScanIssue as DBScanIssue, IssueSeverity as DBIssueSeverity


@pytest.fixture()
def scan_context(db: Session, created_project_id: int):
    scan_id = str(uuid4())
    # Minimal analyzer_results: provide one rule per pillar to satisfy deps
    analyzer_results = {
        "performance_score": {"score": 0.2},  # good
        "crawlable_pages": {"score": 0.4},
        "mobile_friendly": {"score": 0.3},
        "title_presence": {"score": 0.7},
        "meta_description": {"score": 0.6},
        "content_length": {"score": 0.5},
        "serp_position": {"score": 0.5},
        "backlinks": {"score": 0.5},
        "gsc_clicks": {"score": 0.5},
        "accessibility": {"score": 0.5},
        "best_practices": {"score": 0.5},
        "structured_data": {"score": 0.5},
    }
    metrics_json = {
        "catalog_version": "scoring_v1",
        "credits_spent": 12,
        "credits_saved": 3,
        "api_calls_made": 5,
        "cache_hits": 2,
        "total_issues": 4,
        "critical_issues": 1,
        "pages_analyzed": 10,
    }
    scan_result_crud.update_scan_result(
        db,
        scan_id=scan_id,
        project_id=created_project_id,
        scores_json=analyzer_results,  # endpoint will compute_dcs from analyzer_results
        metrics_json=metrics_json,
        status="completed",
        page_id=None,
    )

    # Create some issues across pillars and severity
    issues_in = [
        IssueSchema(
            id="0",
            name="Slow Page Load Times",
            pillar="technical",
            severity=IssueSeverity.HIGH,
            freshness_state="fresh",
            affected_pages_count=8,
            key_metrics=[IssueMetric(name="LCP", value=3.2, unit="s", threshold=2.5)],
            description="",
            why_it_matters="",
            how_calculated="",
            example_pages=[AffectedPage(url="https://example.com/")],
            suggested_actions=[],
        ),
        IssueSchema(
            id="0",
            name="Missing Meta Descriptions",
            pillar="content",
            severity=IssueSeverity.MEDIUM,
            freshness_state="fresh",
            affected_pages_count=12,
            key_metrics=[IssueMetric(name="Coverage", value=65, unit="percent", threshold=95)],
            description="",
            why_it_matters="",
            how_calculated="",
            example_pages=[AffectedPage(url="https://example.com/blog")],
            suggested_actions=[],
        ),
        IssueSchema(
            id="0",
            name="Accessibility",
            pillar="experience",
            severity=IssueSeverity.LOW,
            freshness_state="fresh",
            affected_pages_count=3,
            key_metrics=[],
            description="",
            why_it_matters="",
            how_calculated="",
            example_pages=[],
            suggested_actions=[],
        ),
        IssueSchema(
            id="0",
            name="SERP Rankings",
            pillar="authority",
            severity=IssueSeverity.CRITICAL,
            freshness_state="fresh",
            affected_pages_count=2,
            key_metrics=[],
            description="",
            why_it_matters="",
            how_calculated="",
            example_pages=[],
            suggested_actions=[],
        ),
    ]
    # Create DB issues directly to ensure proper enum type usage
    created_issue_ids = []
    mapping = [
        (issues_in[0], DBIssueSeverity.HIGH),
        (issues_in[1], DBIssueSeverity.MEDIUM),
        (issues_in[2], DBIssueSeverity.LOW),
        (issues_in[3], DBIssueSeverity.CRITICAL),
    ]
    for issue_schema, db_sev in mapping:
        db_obj = DBScanIssue(
            scan_id=scan_id,
            project_id=created_project_id,
            issue_name=issue_schema.name,
            pillar=issue_schema.pillar,
            severity=db_sev,
            description=issue_schema.description,
            why_it_matters=issue_schema.why_it_matters,
            how_to_fix="",
            affected_pages_count=issue_schema.affected_pages_count,
            key_metrics=[m.dict() for m in issue_schema.key_metrics],
            example_pages=[p.dict() for p in issue_schema.example_pages],
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        created_issue_ids.append(str(db_obj.id))

    return {
        "scan_id": scan_id,
        "project_id": created_project_id,
        "issue_ids": created_issue_ids,
    }


def _auth_headers(normal_user_token_headers: dict[str, str]) -> dict[str, str]:
    return normal_user_token_headers


def test_get_latest_scan_summary_no_scans_returns_not_found_payload(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # When no scans exist, latest summary returns a not_found payload, not 404
    resp = client.get(
        f"/api/v1/projects/{created_project_id}/scans/latest/summary",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "not_found"
    assert data["project_id"] == created_project_id
    assert data["dcs_scores"]["overall_score"] == 0


def test_get_scan_summary_happy_path(client: TestClient, db: Session, scan_context, normal_user_token_headers: dict[str, str]):
    scan_id = scan_context["scan_id"]
    project_id = scan_context["project_id"]

    resp = client.get(
        f"/api/v1/projects/{project_id}/scans/{scan_id}/summary",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["scan_id"] == scan_id
    assert data["project_id"] == project_id
    assert isinstance(data["dcs_scores"]["overall_score"], (int, float))
    assert data["total_issues"] >= 0
    assert len(data["dcs_scores"]["pillars"]) > 0


def test_get_scan_issues_filters_pagination(client: TestClient, scan_context, normal_user_token_headers: dict[str, str]):
    scan_id = scan_context["scan_id"]
    project_id = scan_context["project_id"]

    # Filter by severity=high
    resp = client.get(
        f"/api/v1/projects/{project_id}/scans/{scan_id}/issues",
        params={"severity": "high", "page": 1, "page_size": 10},
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["scan_id"] == scan_id
    assert data["page"] == 1
    assert data["page_size"] == 10
    # All returned issues should have severity=high
    for issue in data["issues"]:
        assert issue["severity"] == "high"


def test_get_issue_detail_db_backed(client: TestClient, scan_context, normal_user_token_headers: dict[str, str]):
    project_id = scan_context["project_id"]
    issue_id = scan_context["issue_ids"][0]

    resp = client.get(
        f"/api/v1/projects/{project_id}/issues/{issue_id}",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["issue"]["id"] == issue_id
    assert data["issue"]["pillar"] in {"technical", "content", "authority", "experience", "schema"}


def test_get_issue_evidence_signed_urls(client: TestClient, monkeypatch, scan_context, normal_user_token_headers: dict[str, str]):
    # Patch signing to avoid GCS dependency
    import app.services.evidence_modals as evidence_modals

    def _fake_sign(uri: str, ttl_seconds: int = 300):
        return ("http://signed.local/test", datetime.now(timezone.utc).isoformat())

    monkeypatch.setattr(evidence_modals, "generate_signed_url", _fake_sign)

    project_id = scan_context["project_id"]
    issue_id = scan_context["issue_ids"][0]

    resp = client.get(
        f"/api/v1/projects/{project_id}/issues/{issue_id}/evidence",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["issue_id"] == issue_id
    # items alias should exist and mirror evidence_sources
    assert isinstance(data["items"], list)


def test_get_artifact_signed_url_enforces_ttl_bounds(client: TestClient, monkeypatch, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Patch signing
    import app.services.evidence_modals as evidence_modals

    def _fake_sign(uri: str, ttl_seconds: int = 300):
        return ("http://signed.local/artifact", (datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)).isoformat())

    monkeypatch.setattr(evidence_modals, "generate_signed_url", _fake_sign)

    resp = client.get(
        f"/api/v1/projects/{created_project_id}/artifacts/abc123/signed-url",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["artifact_id"] == "abc123"
    assert "signed_url" in data
    assert data["ttl_seconds"] <= 300


def test_get_issue_chips_happy_path(client: TestClient, db: Session, scan_context, normal_user_token_headers: dict[str, str]):
    # Seed a fresh ExternalApiPayload so freshness shows as not unavailable
    now = datetime.now(timezone.utc)
    payload = ExternalApiPayload(
        provider="psi",
        endpoint="lighthouse",
        params_hash="hash123",
        fetched_at=now,
        ttl_expires_at=now + timedelta(hours=1),
        license_enforced=True,
        gcs_uri="gs://bucket/key",
        checksum_sha256="0" * 64,
        owner_project_id=scan_context["project_id"],
        cost_units=1,
        cost_cents=0,
        derived_metrics={},
    )
    db.add(payload)
    db.commit()

    resp = client.get(
        f"/api/v1/projects/{scan_context['project_id']}/scans/{scan_context['scan_id']}/issues/{scan_context['issue_ids'][0]}/chips",
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["issue_id"] == scan_context["issue_ids"][0]
    assert data["scan_id"] == scan_context["scan_id"]
    assert "cost" in data and "freshness" in data
    assert data["freshness"]["state"] in {"fresh", "stale", "degraded", "unavailable"}
    # TTL semantics are driven by freshness_tracker state; at minimum ensure presence and sane types
    assert isinstance(data["freshness"].get("ttl_remaining_seconds"), int)
    assert data["freshness"]["ttl_remaining_seconds"] >= 0
    assert isinstance(data["freshness"].get("can_force_refresh"), bool)


def test_bulk_action_preview_and_execute(client: TestClient, scan_context, normal_user_token_headers: dict[str, str]):
    project_id = scan_context["project_id"]
    scan_id = scan_context["scan_id"]
    issue_ids = scan_context["issue_ids"]

    # Preview via alias route with query list
    resp_prev = client.get(
        f"/api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/issues/bulk-action-preview",
        params=[("issue_ids", i) for i in issue_ids] + [("action_id", "generate_action_plan")],
        headers=_auth_headers(normal_user_token_headers),
    )
    assert resp_prev.status_code == 200
    prev = resp_prev.json()
    assert prev["action_id"] == "generate_action_plan"
    assert prev["affected_issues_count"] == len(issue_ids)

    # Execute via POST body
    resp_exec = client.post(
        f"/api/v1/projects/{project_id}/scans/{scan_id}/issues/bulk-action",
        params={"action_id": "generate_action_plan"},
        headers={**_auth_headers(normal_user_token_headers), "Content-Type": "application/json"},
        data=json.dumps({"issue_ids": issue_ids, "action_params": {}}),
    )
    assert resp_exec.status_code == 200
    ex = resp_exec.json()
    assert ex.get("success") is True
