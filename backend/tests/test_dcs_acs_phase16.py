import hashlib
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.crud import scan_result as scan_result_crud
from app.models.crawled_page import CrawledPage
from app.models.page_asset import PageAsset
from app.models.scan_orchestration import SubtaskType
from app.services.scan_orchestration_service import ScanOrchestrationService


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _seed_scan_result(db: Session, project_id: int, *, schema_coverage: float = 0.75) -> str:
    scan_id = str(uuid4())
    analyzer_results = {
        "structured_data": {"score": 0.5},
        "content_quality": {"score": 0.6},
    }
    metrics_json = {
        "schema_coverage": schema_coverage,
        "llm_readiness": {
            "pages": [
                {
                    "url": "https://example.com/",
                    "scores": {
                        "answerability": 0.2,
                        "evidence": 0.4,
                        "author_visibility": 0.5,
                    },
                }
            ]
        },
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


def test_budget_estimate_quick(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.post(
        "/api/v1/budgets/estimate",
        json={
            "project_id": created_project_id,
            "scan_type": "quick",
            "max_pages": 10,
            "include_acs": True,
            "include_faq_snippets": False,
        },
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert data["scan_type"] == "quick"
    assert isinstance(data["estimated_credits"], int)
    assert isinstance(data.get("breakdown"), list)


def test_budget_estimate_filters_feature_flags(monkeypatch, client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    base_plan = [
        {"type": SubtaskType.CRAWL_DISCOVERY, "name": "Crawl", "order": 1},
        {"type": SubtaskType.AI_CITATION_DISCOVERY, "name": "ACS Citations", "order": 2},
        {"type": SubtaskType.FAQ_SNIPPET_RECOMMENDATIONS, "name": "FAQ", "order": 3},
    ]

    def fake_plan(self, scan_type: str, scan_config: dict):
        assert scan_type == "quick"
        return base_plan

    def fake_estimate(self, plan):
        # return 5 credits per planned item to make assertions straightforward
        return len(plan) * 5

    monkeypatch.setattr(ScanOrchestrationService, "_plan_subtasks", fake_plan)
    monkeypatch.setattr(ScanOrchestrationService, "_estimate_credits", fake_estimate)

    resp = client.post(
        "/api/v1/budgets/estimate",
        json={
            "project_id": created_project_id,
            "scan_type": "quick",
            "include_acs": False,
            "include_faq_snippets": False,
        },
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["estimated_credits"] == 5  # only crawl task retained
    assert all("ACS" not in item.get("type", "") for item in data["breakdown"])

    resp_all = client.post(
        "/api/v1/budgets/estimate",
        json={
            "project_id": created_project_id,
            "scan_type": "quick",
            "include_acs": True,
            "include_faq_snippets": True,
        },
        headers=normal_user_token_headers,
    )
    assert resp_all.status_code == 200
    data_all = resp_all.json()
    assert data_all["estimated_credits"] == 15
    assert any("FAQ" in item.get("name", "") for item in data_all["breakdown"])


def test_budget_estimate_invalid_scan_type_returns_400(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.post(
        "/api/v1/budgets/estimate",
        json={
            "project_id": created_project_id,
            "scan_type": "invalid",
        },
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 400
    assert "Invalid" in resp.text


def test_budget_estimate_missing_project_returns_404(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.post(
        "/api/v1/budgets/estimate",
        json={
            "project_id": created_project_id + 999,
            "scan_type": "quick",
        },
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 404


def test_llm_txt_drafts_crud(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Save draft
    save = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/llm-txt/drafts",
        json={"domain": "example.com", "content": "User-Agent: *\nAllow: /\n"},
        headers=normal_user_token_headers,
    )
    assert save.status_code == 200, save.text
    draft = save.json()
    draft_id = draft.get("draft_id")
    assert draft_id

    # List drafts
    lst = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/llm-txt/drafts",
        headers=normal_user_token_headers,
    )
    assert lst.status_code == 200, lst.text
    obj = lst.json()
    drafts = obj.get("drafts", [])
    assert any(d.get("draft_id") == draft_id for d in drafts)

    # Get single draft
    get_one = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/llm-txt/drafts/{draft_id}",
        headers=normal_user_token_headers,
    )
    assert get_one.status_code == 200, get_one.text
    single = get_one.json()
    assert single.get("content", "").startswith("User-Agent:")

    # Delete draft
    delete = client.delete(
        f"/api/v1/dcs-acs/projects/{created_project_id}/llm-txt/drafts/{draft_id}",
        headers=normal_user_token_headers,
    )
    assert delete.status_code == 200, delete.text
    assert delete.json().get("deleted") is True


def test_visual_health_screenshot_download(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Seed a crawled page and a screenshot asset
    url = "https://example.com/"
    page = CrawledPage(
        project_id=created_project_id,
        url=url,
        url_checksum=_sha1(url),
        http_status=200,
    )
    db.add(page)
    db.commit()
    db.refresh(page)

    asset = PageAsset(
        project_id=created_project_id,
        page_id=page.id,
        asset_type="screenshot",
        gcs_uri="file:///tmp/fake-screenshot.png",
        checksum_sha256="0" * 64,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    # Request signed URL
    resp = client.get(
        f"/api/v1/visual-health/projects/{created_project_id}/screenshots/{asset.id}/download",
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert data["screenshot_id"] == asset.id
    assert isinstance(data.get("signed_url"), str)
    assert data["signed_url"].startswith("file://")
    meta = data.get("meta", {})
    assert meta.get("asset_type") == "screenshot"


def test_acs_overview_happy_path(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    scan_id = _seed_scan_result(db, created_project_id, schema_coverage=0.8)

    resp = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/scans/{scan_id}/acs/overview",
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert 0 <= data["acs_score"] <= 5
    readiness = data["readiness"]
    assert pytest.approx(readiness["schema_coverage"], rel=1e-3) == 0.8
    assert "citation_score" in readiness


def test_acs_recommendations_happy_path(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    scan_id = _seed_scan_result(db, created_project_id, schema_coverage=0.2)

    resp = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/scans/{scan_id}/acs/recommendations",
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert isinstance(data.get("recommendations"), list)
    assert len(data["recommendations"]) > 0


def test_llm_txt_generate_uses_local_llm(monkeypatch, client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    class FakeVertex:
        def __init__(self):
            self.local_llm = object()

        async def generate_text(self, prompt: str, max_tokens: int = 700):
            assert "llm.txt" in prompt
            return "User-Agent: GPTBot\nAllow: /\n"

    monkeypatch.setattr("app.api.v1.endpoints.dcs_results.VertexAIService", lambda: FakeVertex())

    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/llm-txt/generate",
        json={"domain": "example.com"},
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["project_id"] == created_project_id
    assert data["provider"] == "local-llm"
    assert data["content"].startswith("User-Agent:")


def test_llm_txt_generate_missing_project_returns_404(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id + 999}/llm-txt/generate",
        json={},
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 404


def test_bot_logs_parse_happy_path(monkeypatch, client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    def fake_call(db, *, current_user, provider, endpoint, project_id, envelope_id, params, stale_ok):
        assert provider == "ai_botlogs"
        assert endpoint == "parse"
        return ({"entries": ["GPTBot"]}, 300, "cache", "key")

    monkeypatch.setattr("app.api.v1.endpoints.dcs_results.call_provider_internal", fake_call)

    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id}/bot-logs/parse",
        json={"log_text": "127.0.0.1 - - [timestamp] \"GET / HTTP/1.1\""},
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["entries"] == ["GPTBot"]


def test_bot_logs_parse_missing_project_returns_404(client: TestClient, created_project_id: int, normal_user_token_headers: dict[str, str]):
    resp = client.post(
        f"/api/v1/dcs-acs/projects/{created_project_id + 999}/bot-logs/parse",
        json={"log_text": "noop"},
        headers=normal_user_token_headers,
    )
    assert resp.status_code == 404
