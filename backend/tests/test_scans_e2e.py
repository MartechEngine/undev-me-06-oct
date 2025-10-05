from unittest.mock import patch, ANY

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.auth import actions as auth_actions


@patch("app.worker.orchestrator.start_scan.delay")
def test_create_scan_e2e(
    mock_start_scan_delay,
    client: TestClient,
    db: Session,
    normal_user_token_headers: dict[str, str],
    created_project_id: int,
):
    """Test the full end-to-end flow for creating a scan."""
    # Arrange
    user = auth_actions.get_user_by_email(db, email="test@example.com")
    data = {"scan_type": "crawl", "target": "https://example.com"}

    # Act
    response = client.post(
        f"{settings.API_V1_STR}/scans/projects/{created_project_id}/scan",
        headers=normal_user_token_headers,
        json=data,
    )

    # Assert
    assert response.status_code == 202
    body = response.json()
    assert body.get("msg") == "Scan initiated successfully"
    assert body.get("scan_id")
    # Ensure a scan_id was generated and passed to orchestrator
    assert response.headers.get("x-scan-id")
    mock_start_scan_delay.assert_called_once_with(
        user_email=user.email,
        project_id=created_project_id,
        scan_type="crawl",
        target="https://example.com",
        scan_id=ANY,
    )
