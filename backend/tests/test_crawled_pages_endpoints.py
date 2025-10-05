from __future__ import annotations

from datetime import datetime, timezone
import hashlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.crawled_page import CrawledPage


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _seed_page(db: Session, project_id: int, url: str = "https://example.com/", status: int = 200) -> CrawledPage:
    page = CrawledPage(
        project_id=project_id,
        url=url,
        url_checksum=_sha1(url),
        http_status=status,
        last_crawled_at=datetime.now(timezone.utc),
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    return page


def _auth(h: dict[str, str]) -> dict[str, str]:
    return h


def test_crawled_pages_list_and_detail(client: TestClient, db: Session, created_project_id: int, normal_user_token_headers: dict[str, str]):
    # Seed two pages
    p1 = _seed_page(db, created_project_id, url="https://example.com/", status=200)
    _seed_page(db, created_project_id, url="https://example.com/404", status=404)

    # List with filter status_code=200 via DCS-ACS alias
    resp = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/crawled-pages",
        params={"status_code": 200},
        headers=_auth(normal_user_token_headers),
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total"] >= 1
    # All returned pages match filter
    for item in data["pages"]:
        assert item["status_code"] == 200
        assert "url" in item
        assert "crawled_at" in item

    # Detail fetch
    resp2 = client.get(
        f"/api/v1/dcs-acs/projects/{created_project_id}/crawled-pages/{p1.id}",
        headers=_auth(normal_user_token_headers),
    )
    assert resp2.status_code == 200, resp2.text
    detail = resp2.json()
    assert detail["id"] == p1.id
    assert detail["url"] == p1.url
    assert detail["status_code"] == 200
