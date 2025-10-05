from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.crud import scan_result as scan_result_crud
from app.models.crawled_page import CrawledPage
from app.models.project import Project


def _seed_crawled_page(db: Session, project_id: int, url: str) -> CrawledPage:
    page = CrawledPage(
        project_id=project_id,
        url=url,
        url_checksum=_sha1(url),
        http_status=200,
        last_crawled_at=datetime.now(timezone.utc),
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    return page


def _sha1(text: str) -> str:
    import hashlib
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _seed_scan(db: Session, project_id: int) -> str:
    scan_id = str(uuid4())
    analyzer_results = {"structured_data": {"score": 0.5}}
    metrics_json = {
        "schema_coverage": 0.6,
        "pages_analyzed": 5,
        "total_issues": 2,
        "critical_issues": 1,
    }
    scan_result_crud.update_scan_result(
        db,
        scan_id=scan_id,
        project_id=project_id,
        scores_json=analyzer_results,
        metrics_json=metrics_json,
        status="completed",
        page_id=None,
    )
    return scan_id


def _auth(h: dict[str, str]) -> dict[str, str]:
    return h


# --- On-Page Check ---

def test_on_page_check_happy_path(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    url = "https://example.com/"
    _seed_crawled_page(db, created_project_id, url)

    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/on-page-check",
        params={"url": url, "device": "desktop"},
        headers=_auth(normal_user_token_headers),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["url"] == url
    assert isinstance(data.get("overall_score"), int)
    assert "factors" in data and isinstance(data["factors"], list)
    assert data["metadata"].get("crawled_at") is not None


def test_on_page_check_domain_validation(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Set a primary domain and use a non-matching URL
    project = db.get(Project, created_project_id)
    project.primary_domain = "example.com"
    db.commit()

    bad_url = "https://not-example.org/"
    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/on-page-check",
        params={"url": bad_url},
        headers=_auth(normal_user_token_headers),
    )
    assert resp.status_code == 400
    assert "does not belong" in resp.text


# --- AI Summary ---

def test_ai_summary_happy_path(monkeypatch, client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    scan_id = _seed_scan(db, created_project_id)

    class FakeAISummary:
        async def generate_summary(self, project_id: int, scan_id: str, include_evidence: bool = True, compare_with_previous: bool = True):
            return {
                "scan_id": scan_id,
                "project_id": project_id,
                "narrative": {"summary": "Test summary", "word_count": 2, "key_findings": ["ok"]},
                "improvements": [],
                "regressions": [],
                "recommendations": [],
                "evidence_citations": [],
            }

    monkeypatch.setattr("app.api.v1.endpoints.dcs_results.AISummaryService", lambda db: FakeAISummary())

    resp = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/scans/{scan_id}/ai-summary",
        headers=_auth(normal_user_token_headers),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["scan_id"] == scan_id
    assert data["project_id"] == created_project_id
    assert "narrative" in data


# --- Schema Manager ---

def test_schema_endpoints_detect_validate_coverage_and_suggest(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Detect (no schemas yet)
    detect = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/schema/detect",
        headers=_auth(normal_user_token_headers),
    )
    assert detect.status_code == 200, detect.text
    dd = detect.json()
    assert dd["total_pages"] >= 0

    # Validate (missing required field -> invalid)
    payload = {"@context": "https://schema.org", "@type": "Organization"}
    validate = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/schema/validate",
        json=payload,
        headers=_auth(normal_user_token_headers),
    )
    assert validate.status_code == 200, validate.text
    vd = validate.json()
    assert vd["schema_type"] == "Organization"
    assert vd["valid"] is False
    assert any(e.get("field") == "name" for e in vd["errors"])  # required field missing

    # Coverage
    coverage = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/schema/coverage",
        headers=_auth(normal_user_token_headers),
    )
    assert coverage.status_code == 200, coverage.text
    cv = coverage.json()
    assert "coverage_percentage" in cv

    # Suggest for a blog URL
    suggest = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/schema/suggest",
        params={"page_url": "https://example.com/blog/how-to"},
        headers=_auth(normal_user_token_headers),
    )
    assert suggest.status_code == 200, suggest.text
    sg = suggest.json()
    assert any(s.get("type") == "Article" for s in sg.get("suggestions", []))


# --- CWV alias ---

def test_core_web_vitals_alias(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/performance/core-web-vitals",
        headers=_auth(normal_user_token_headers),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert {"lcp_seconds", "fid_ms", "cls_score"}.issubset(set(data.keys()))
