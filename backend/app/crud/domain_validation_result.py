from __future__ import annotations

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.domain_validation_result import DomainValidationResult


def create_result(
    db: Session,
    *,
    project_id: int,
    method: str = "auto",
    status: str = "queued",
    message: Optional[str] = None,
    checks: Optional[Dict[str, Any]] = None,
) -> DomainValidationResult:
    row = DomainValidationResult(
        project_id=project_id,
        method=method,
        status=status,
        message=message,
        checks=checks or {},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_result_status(
    db: Session,
    *,
    result_id: int,
    status: str,
    message: Optional[str] = None,
    checks: Optional[Dict[str, Any]] = None,
) -> DomainValidationResult:
    row = db.query(DomainValidationResult).filter(DomainValidationResult.id == result_id).first()
    if not row:
        raise ValueError("NOT_FOUND")
    row.status = status
    if message is not None:
        row.message = message
    if checks is not None:
        row.checks = checks
    row.updated_at = func.now()  # ensure timestamp bump
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def latest_for_project(db: Session, *, project_id: int) -> Optional[DomainValidationResult]:
    return (
        db.query(DomainValidationResult)
        .filter(DomainValidationResult.project_id == project_id)
        .order_by(DomainValidationResult.created_at.desc())
        .first()
    )
