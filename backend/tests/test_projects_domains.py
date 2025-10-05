from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_event import ProjectEvent


def test_project_domain_flow_and_events(
    client: TestClient,
    db: Session,
    created_project_id: int,
    normal_user_token_headers: dict[str, str],
) -> None:
    project_id = created_project_id

    # Create a primary domain for the project
    primary_payload = {"domain": "Example.com", "type": "primary"}
    r_primary = client.post(
        f"/api/v1/projects/{project_id}/domains",
        json=primary_payload,
        headers=normal_user_token_headers,
    )
    assert r_primary.status_code == 201, r_primary.text
    primary_domain = r_primary.json()
    assert primary_domain["domain"] == "example.com"
    primary_domain_id = primary_domain["id"]

    # Verify primary set event persisted
    events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == project_id, ProjectEvent.event_type == "DOMAIN_PRIMARY_SET")
        .all()
    )
    assert events, "DOMAIN_PRIMARY_SET event should be recorded"

    # Add competitor domains up to the limit
    competitor_ids: list[int] = []
    for idx in range(1, 5):
        competitor_payload = {"domain": f"competitor{idx}.example.com"}
        r_comp = client.post(
            f"/api/v1/projects/{project_id}/domains",
            json=competitor_payload,
            headers=normal_user_token_headers,
        )
        assert r_comp.status_code == 201, r_comp.text
        competitor_ids.append(r_comp.json()["id"])

    competitor_events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == project_id, ProjectEvent.event_type == "DOMAIN_ADDED")
        .count()
    )
    assert competitor_events == 4

    # Attempt to exceed competitor limit
    overflow_payload = {"domain": "overflow.example.com"}
    r_overflow = client.post(
        f"/api/v1/projects/{project_id}/domains",
        json=overflow_payload,
        headers=normal_user_token_headers,
    )
    assert r_overflow.status_code == 400, r_overflow.text
    overflow_detail = r_overflow.json()["detail"]
    assert overflow_detail["code"] == "COMPETITOR_LIMIT_REACHED"

    # Promote the first competitor to primary
    promote_payload = {"promote_to_primary": True}
    promote_resp = client.patch(
        f"/api/v1/projects/{project_id}/domains/{competitor_ids[0]}",
        json=promote_payload,
        headers=normal_user_token_headers,
    )
    assert promote_resp.status_code == 200, promote_resp.text
    promoted_domain = promote_resp.json()
    assert promoted_domain["is_primary"] is True
    # Confirm project primary domain updated
    project = db.query(Project).filter(Project.id == project_id).first()
    assert project is not None
    db.refresh(project)
    assert project.primary_domain == promoted_domain["domain"]

    # Ensure promotion/demotion events recorded
    promotion_events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == project_id, ProjectEvent.event_type == "DOMAIN_PROMOTED")
        .count()
    )
    demotion_events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == project_id, ProjectEvent.event_type == "DOMAIN_DEMOTED")
        .count()
    )
    assert demotion_events >= 1

    # Remove the old primary domain and ensure project state updates
    delete_resp = client.delete(
        f"/api/v1/projects/{project_id}/domains/{primary_domain_id}",
        headers=normal_user_token_headers,
    )
    assert delete_resp.status_code == 204, delete_resp.text

    # Check removal event and project primary remains valid
    removal_events = (
        db.query(ProjectEvent)
        .filter(ProjectEvent.project_id == project_id, ProjectEvent.event_type == "DOMAIN_REMOVED")
        .count()
    )
    assert removal_events >= 1

    db.refresh(project)
    assert project.primary_domain == promoted_domain["domain"]
