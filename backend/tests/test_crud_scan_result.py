from __future__ import annotations

from sqlalchemy.orm import Session
from decimal import Decimal

from app.crud.scan_result import update_scan_result, get_by_scan


def test_update_scan_result_populates_dcs_score_from_analyzer_results(db: Session, created_project_id: int):
    scan_id = "scan-crud-dcs-1"
    analyzer_results = {
        # No top-level 'dcs' or 'overall' keys on purpose; service must compute
        "performance_score": {"score": 0.8},
        "structured_data": {"score": 0.6},
    }
    metrics_json = {"catalog_version": "scoring_v1"}

    row = update_scan_result(
        db,
        scan_id=scan_id,
        project_id=created_project_id,
        scores_json=analyzer_results,
        metrics_json=metrics_json,
        status="completed",
        page_id=None,
    )

    # Refetch and assert dcs_score is populated and numeric
    fetched = get_by_scan(db, project_id=created_project_id, scan_id=scan_id, page_id=None)
    assert fetched is not None
    # dcs_score may be stored as Decimal via SQLAlchemy; accept Decimal or float
    assert isinstance(fetched.dcs_score, (float, Decimal))
    # 0..100 range per compute_dcs scaling
    assert 0.0 <= float(fetched.dcs_score) <= 100.0
