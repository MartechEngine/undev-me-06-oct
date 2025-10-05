from __future__ import annotations

from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.project_settings import ProjectSettings


def get_by_project(db: Session, *, project_id: int) -> Optional[ProjectSettings]:
    return (
        db.query(ProjectSettings)
        .filter(ProjectSettings.project_id == project_id)
        .first()
    )


def upsert_merge(db: Session, *, project_id: int, settings: Dict[str, Any]) -> ProjectSettings:
    row = get_by_project(db, project_id=project_id)
    if row is None:
        row = ProjectSettings(project_id=project_id, settings=settings or {})
        db.add(row)
        db.commit()
        db.refresh(row)
        return row
    # Shallow merge (top-level keys)
    base = dict(row.settings or {})
    base.update(settings or {})
    row.settings = base
    row.updated_at = func.now()
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def replace(db: Session, *, project_id: int, settings: Dict[str, Any]) -> ProjectSettings:
    row = get_by_project(db, project_id=project_id)
    if row is None:
        row = ProjectSettings(project_id=project_id, settings=settings or {})
        db.add(row)
    else:
        row.settings = settings or {}
        row.updated_at = func.now()
        db.add(row)
    db.commit()
    db.refresh(row)
    return row
