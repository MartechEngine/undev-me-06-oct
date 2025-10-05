from __future__ import annotations

from app.services.scan_orchestration_service import ScanOrchestrationService
from app.models.scan_orchestration import ScanStage
from sqlalchemy.orm import Session


def test_stage_transition_rules_valid_and_invalid(db: Session):
    svc = ScanOrchestrationService(db)

    # Valid transitions
    assert svc._is_valid_transition(ScanStage.QUEUED, ScanStage.RESERVING_CREDITS) is True
    assert svc._is_valid_transition(ScanStage.RUNNING_SUBTASKS, ScanStage.AGGREGATING) is True
    assert svc._is_valid_transition(ScanStage.SCORING, ScanStage.COMPLETED) is True

    # Invalid transitions
    assert svc._is_valid_transition(ScanStage.QUEUED, ScanStage.COMPLETED) is False
    assert svc._is_valid_transition(ScanStage.COMPLETED, ScanStage.RUNNING_SUBTASKS) is False
