from typing import List, Optional, Any, Dict
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, case

from app.models.scan_issue import ScanIssue, IssueSeverity
from app.schemas.dcs_results import Issue as IssueSchema

def create_scan_issue(db: Session, *, issue_in: IssueSchema, scan_id: str, project_id: int) -> ScanIssue:
    """Create a new scan issue."""
    db_obj = ScanIssue(
        scan_id=scan_id,
        project_id=project_id,
        issue_name=issue_in.name,
        pillar=issue_in.pillar,
        severity=issue_in.severity,
        description=issue_in.description,
        why_it_matters=issue_in.why_it_matters,
        how_to_fix="",  # Placeholder, to be populated later
        affected_pages_count=issue_in.affected_pages_count,
        key_metrics=issue_in.key_metrics,
        example_pages=[p.dict() for p in issue_in.example_pages],
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def list_issues_for_scan(
    db: Session,
    *,
    scan_id: str,
    skip: int = 0,
    limit: int = 100,
    filters: Optional[Dict[str, Any]] = None,
    sort_by: Optional[str] = None,
    sort_order: str = "desc",
) -> List[ScanIssue]:
    """List issues for a scan with optional filters and server-side sorting."""
    query = db.query(ScanIssue).filter(ScanIssue.scan_id == scan_id)

    # Filters
    if filters:
        if 'pillar' in filters and filters['pillar']:
            query = query.filter(ScanIssue.pillar == filters['pillar'])
        if 'severity' in filters and filters['severity']:
            sev_val = filters['severity']
            if isinstance(sev_val, str):
                try:
                    sev_val = IssueSeverity(sev_val)
                except Exception:
                    sev_val = None
            if sev_val is not None:
                # Compare against enum value (lowercase label) to match DB enum
                sev_db_value = getattr(sev_val, 'value', sev_val)
                query = query.filter(ScanIssue.severity == sev_db_value)

    # Sorting
    order_func = desc if (str(sort_order).lower() == "desc") else asc
    if sort_by == "name":
        query = query.order_by(order_func(ScanIssue.issue_name))
    elif sort_by == "pillar":
        query = query.order_by(order_func(ScanIssue.pillar))
    elif sort_by == "severity":
        # Custom severity order: critical > high > medium > low
        # Compare against enum values (lowercase) to match DB labels
        severity_order = case(
            (
                ScanIssue.severity == IssueSeverity.CRITICAL.value, 0
            ), (
                ScanIssue.severity == IssueSeverity.HIGH.value, 1
            ), (
                ScanIssue.severity == IssueSeverity.MEDIUM.value, 2
            ), (
                ScanIssue.severity == IssueSeverity.LOW.value, 3
            ), else_=4,
        )
        query = query.order_by(order_func(severity_order))
    elif sort_by == "affected_pages":
        query = query.order_by(order_func(ScanIssue.affected_pages_count))
    elif sort_by == "created_at":
        query = query.order_by(order_func(ScanIssue.created_at))
    else:
        # Default sort: newest first
        query = query.order_by(desc(ScanIssue.created_at))

    return query.offset(skip).limit(limit).all()




