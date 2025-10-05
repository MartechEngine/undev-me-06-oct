from __future__ import annotations

from typing import Optional, Dict, Any
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.scan_result import ScanResult
from app.services.score_aggregation import compute_dcs


def get_by_scan(
    db: Session,
    *,
    project_id: int,
    scan_id: str,
    page_id: Optional[int] = None,
) -> Optional[ScanResult]:
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    
    # CRITICAL FIX: Expire all cached instances to ensure we get fresh data from DB
    db.expire_all()
    
    q = db.query(ScanResult).filter(
        ScanResult.project_id == project_id,
        ScanResult.scan_id == scan_id,
    )
    if page_id is None:
        q = q.filter(ScanResult.page_id.is_(None))
    else:
        q = q.filter(ScanResult.page_id == page_id)
    
    result = q.first()
    
    # DIAGNOSTIC: Log what we retrieved
    if result:
        scores_len = len(result.scores_json) if isinstance(result.scores_json, dict) else 0
        metrics_len = len(result.metrics_json) if isinstance(result.metrics_json, dict) else 0
        logger.info(
            f"Retrieved scan result for {scan_id}",
            extra={
                "scan_id": scan_id,
                "project_id": project_id,
                "row_id": result.id,
                "status": result.status,
                "scores_json_len": scores_len,
                "metrics_json_len": metrics_len,
                "scores_json_type": type(result.scores_json).__name__,
                "metrics_json_type": type(result.metrics_json).__name__,
            }
        )
    else:
        logger.warning(
            f"No scan result found for {scan_id}",
            extra={"scan_id": scan_id, "project_id": project_id, "page_id": page_id}
        )
    
    return result


def ensure_scan_row(
    db: Session,
    *,
    project_id: int,
    scan_id: str,
    page_id: Optional[int] = None,
    status: str = "running",
) -> ScanResult:
    from app.core.logging import get_logger
    from sqlalchemy.exc import IntegrityError
    logger = get_logger(__name__)
    
    # CRITICAL FIX: Try to get existing row first (with fresh data)
    row = get_by_scan(db, project_id=project_id, scan_id=scan_id, page_id=page_id)
    if row is not None:
        logger.debug(
            f"Found existing scan_result row {row.id} for {scan_id}",
            extra={"scan_id": scan_id, "row_id": row.id}
        )
        return row
    
    # CRITICAL FIX: Handle race condition - multiple workers may try to create same row
    try:
        logger.info(
            f"Creating new scan_result row for {scan_id}",
            extra={"scan_id": scan_id, "project_id": project_id, "page_id": page_id}
        )
        row = ScanResult(
            project_id=project_id,
            scan_id=scan_id,
            page_id=page_id,
            status=status,
            scores_json={},
            metrics_json={},
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        logger.info(
            f"Created scan_result row {row.id} for {scan_id}",
            extra={"scan_id": scan_id, "row_id": row.id}
        )
        return row
    except IntegrityError:
        # Another worker created the row, rollback and fetch it
        db.rollback()
        logger.warning(
            f"Race condition detected for {scan_id}, fetching existing row",
            extra={"scan_id": scan_id, "project_id": project_id, "page_id": page_id}
        )
        row = get_by_scan(db, project_id=project_id, scan_id=scan_id, page_id=page_id)
        if row is None:
            # This should never happen, but handle it gracefully
            logger.error(
                f"Failed to fetch scan_result after IntegrityError for {scan_id}",
                extra={"scan_id": scan_id, "project_id": project_id}
            )
            raise RuntimeError(f"Failed to ensure scan_result row for {scan_id}")
        logger.info(
            f"Retrieved existing scan_result row {row.id} after race condition for {scan_id}",
            extra={"scan_id": scan_id, "row_id": row.id}
        )
        return row


def get_recent_scans_for_project(db: Session, *, project_id: int, limit: int = 5) -> list[ScanResult]:
    """
    Get a list of the most recent scans for a project.
    """
    return (
        db.query(ScanResult)
        .filter(
            ScanResult.project_id == project_id,
            ScanResult.page_id.is_(None),  # Ensure it's an aggregate scan
        )
        .order_by(desc(ScanResult.started_at))
        .limit(limit)
        .all()
    )

def get_latest_completed_scan_with_data(db: Session, *, project_id: int) -> Optional[ScanResult]:
    """
    Get the most recent completed scan for a project that has both scores_json and metrics_json populated.

    This avoids selecting rows that were marked completed without persisting analyzer results/metrics,
    which would cause the summary endpoint to return 404 and the frontend to render empty cards.
    """
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    
    # CRITICAL FIX: Expire all cached instances to ensure we get fresh data from DB
    db.expire_all()
    
    # CRITICAL FIX: Increased limit from 15 to 50 to check more historical scans
    rows = (
        db.query(ScanResult)
        .filter(
            ScanResult.project_id == project_id,
            ScanResult.status == "completed",
            ScanResult.page_id.is_(None),  # Ensure it's an aggregate scan
        )
        .order_by(desc(ScanResult.completed_at))
        .limit(50)
        .all()
    )

    if not rows:
        logger.warning(
            f"No completed scans found for project {project_id}",
            extra={"project_id": project_id}
        )
        return None

    skipped_count = 0
    for idx, r in enumerate(rows):
        try:
            has_scores = isinstance(r.scores_json, dict) and len(r.scores_json) > 0
            has_metrics = isinstance(r.metrics_json, dict) and len(r.metrics_json) > 0
            
            if has_scores and has_metrics:
                if skipped_count > 0:
                    logger.warning(
                        f"Found valid scan after skipping {skipped_count} empty scans for project {project_id}",
                        extra={
                            "project_id": project_id,
                            "scan_id": r.scan_id,
                            "skipped_count": skipped_count,
                            "scan_index": idx,
                        }
                    )
                return r
            else:
                skipped_count += 1
                logger.debug(
                    f"Skipping scan {r.scan_id} - empty data",
                    extra={
                        "project_id": project_id,
                        "scan_id": r.scan_id,
                        "has_scores": has_scores,
                        "has_metrics": has_metrics,
                        "scores_len": len(r.scores_json) if isinstance(r.scores_json, dict) else 0,
                        "metrics_len": len(r.metrics_json) if isinstance(r.metrics_json, dict) else 0,
                    }
                )
        except Exception as e:
            # If any row fails to deserialize JSON, skip it
            skipped_count += 1
            logger.warning(
                f"Failed to check scan {r.scan_id} for project {project_id}: {e}",
                extra={
                    "project_id": project_id,
                    "scan_id": r.scan_id,
                    "error": str(e),
                }
            )
            continue
    
    # CRITICAL FIX: Log when all scans are empty and try fallback
    logger.error(
        f"All {len(rows)} completed scans for project {project_id} have empty data",
        extra={
            "project_id": project_id,
            "total_scans_checked": len(rows),
            "skipped_count": skipped_count,
        }
    )
    
    # Fallback: Try to get the latest completed scan regardless of data
    # This helps diagnose the issue
    fallback_scan = get_latest_completed_scan(db=db, project_id=project_id)
    if fallback_scan:
        logger.warning(
            f"Fallback: Found latest completed scan {fallback_scan.scan_id} but it has no data",
            extra={
                "project_id": project_id,
                "scan_id": fallback_scan.scan_id,
                "status": fallback_scan.status,
                "completed_at": fallback_scan.completed_at.isoformat() if fallback_scan.completed_at else None,
            }
        )
    
    return None


def get_latest_completed_scan(db: Session, *, project_id: int) -> Optional[ScanResult]:
    """
    Get the most recent completed scan for a project.

    This retrieves the aggregate scan result (where page_id is None).
    """
    return (
        db.query(ScanResult)
        .filter(
            ScanResult.project_id == project_id,
            ScanResult.status == "completed",
            ScanResult.page_id.is_(None),  # Ensure it's an aggregate scan
        )
        .order_by(desc(ScanResult.completed_at))
        .first()
    )

def list_scans_for_project(db: Session, *, project_id: int) -> list[ScanResult]:
    """
    Get a list of all scans for a project.
    """
    return (
        db.query(ScanResult)
        .filter(
            ScanResult.project_id == project_id,
            ScanResult.page_id.is_(None),  # Ensure it's an aggregate scan
        )
        .order_by(desc(ScanResult.started_at))
        .all()
    )

def get_scan_by_scan_id(db: Session, *, scan_id: str, project_id: int) -> Optional[ScanResult]:
    """Get a scan result by its scan_id and project_id."""
    return (
        db.query(ScanResult)
        .filter(ScanResult.scan_id == scan_id, ScanResult.project_id == project_id)
        .first()
    )


def update_scan_result(
    db: Session,
    *,
    scan_id: str,
    project_id: int,
    scores_json: Dict[str, Any],
    metrics_json: Dict[str, Any],
    status: str = "completed",
    page_id: Optional[int] = None,
) -> ScanResult:
    """Create or update the aggregate scan result row.

    If a row doesn't exist for (project_id, scan_id, page_id), it will be created.
    Sets completed_at when status transitions to completed.
    """
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    
    row = ensure_scan_row(db, project_id=project_id, scan_id=scan_id, page_id=page_id)

    # CRITICAL FIX: Log before update to diagnose empty data issue
    scores_is_dict = isinstance(scores_json, dict)
    metrics_is_dict = isinstance(metrics_json, dict)
    scores_len = len(scores_json) if scores_is_dict else 0
    metrics_len = len(metrics_json) if metrics_is_dict else 0
    
    logger.info(
        f"Updating scan result for {scan_id}",
        extra={
            "scan_id": scan_id,
            "project_id": project_id,
            "scores_json_type": type(scores_json).__name__,
            "metrics_json_type": type(metrics_json).__name__,
            "scores_json_len": scores_len,
            "metrics_json_len": metrics_len,
            "scores_is_dict": scores_is_dict,
            "metrics_is_dict": metrics_is_dict,
            "status": status,
        }
    )

    # CRITICAL FIX: Ensure JSON data is properly assigned
    # SQLAlchemy's JSON type requires explicit mutation detection
    # Only convert to dict if the input is actually a dict, otherwise preserve empty dict
    if isinstance(scores_json, dict):
        row.scores_json = dict(scores_json)
    else:
        logger.warning(f"scores_json is not a dict for {scan_id}, type={type(scores_json)}")
        row.scores_json = {}
        
    if isinstance(metrics_json, dict):
        row.metrics_json = dict(metrics_json)
    else:
        logger.warning(f"metrics_json is not a dict for {scan_id}, type={type(metrics_json)}")
        row.metrics_json = {}
    row.status = status
    
    # Force SQLAlchemy to detect the change
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(row, "scores_json")
    flag_modified(row, "metrics_json")

    # Optionally set a numeric dcs_score if present in scores
    try:
        # Primary key is 'dcs' from score_aggregation.compute_dcs
        dcs_val = row.scores_json.get("dcs")
        if not isinstance(dcs_val, (int, float)):
            # Fallback to 'overall' for backward compatibility
            dcs_val = row.scores_json.get("overall")
        if isinstance(dcs_val, (int, float)):
            row.dcs_score = round(float(dcs_val), 1)
    except Exception:
        pass

    # If not derived directly from scores_json keys, compute from analyzer_results
    # This keeps scores_json as analyzer_results (for deterministic recompute)
    # while ensuring dcs_score column is populated for dashboards/ordering.
    try:
        if getattr(row, "dcs_score", None) is None and isinstance(row.scores_json, dict):
            metrics = row.metrics_json if isinstance(row.metrics_json, dict) else {}
            computed = compute_dcs(
                row.scores_json,
                catalog_version=metrics.get("catalog_version", "scoring_v1"),
            )
            dcs_from_computed = computed.get("dcs")
            if isinstance(dcs_from_computed, (int, float)):
                row.dcs_score = round(float(dcs_from_computed), 1)
    except Exception:
        # Best-effort only; leave dcs_score unset if computation fails
        pass

    if status == "completed" and row.completed_at is None:
        row.completed_at = datetime.now(timezone.utc)

    db.add(row)
    db.commit()
    
    # CRITICAL FIX: Expire the row to force fresh load from DB
    # This ensures that any subsequent queries in the same session get the committed data
    db.expire(row)
    db.refresh(row)
    
    # CRITICAL FIX: Verify data was persisted after commit
    logger.info(
        f"Scan result committed for {scan_id}",
        extra={
            "scan_id": scan_id,
            "row_id": row.id,
            "scores_json_len": len(row.scores_json) if isinstance(row.scores_json, dict) else 0,
            "metrics_json_len": len(row.metrics_json) if isinstance(row.metrics_json, dict) else 0,
            "status": row.status,
        }
    )
    
    return row




