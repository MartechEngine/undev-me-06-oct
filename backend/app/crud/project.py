from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.project import Project
from app.services.domain_normalize import normalize_domain


def create_project(db: Session, *, user_id: int, name: str, primary_domain: Optional[str] = None) -> Project:
    # DB schema uses owner_id
    # Always set status explicitly to avoid NOT NULL violations if DB default is absent
    proj = Project(owner_id=user_id, name=name, status="active")
    if primary_domain:
        nd = normalize_domain(primary_domain)
        # Allow same primary_domain across different projects for the same user
        proj.primary_domain = nd
    # Ensure updated_at is not NULL on insert
    proj.updated_at = func.now()
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj


essential_fields = (Project.id, Project.name, Project.owner_id, Project.status)


def list_projects_by_user(db: Session, *, user_id: int, include_archived: bool = False) -> List[Project]:
    q = db.query(Project)
    q = q.filter(Project.owner_id == user_id)
    if not include_archived:
        q = q.filter(Project.status == "active")
    else:
        q = q.filter(Project.status.in_(["active", "archived"]))
    return q.order_by(Project.id.desc()).all()


def get_owned_project(db: Session, *, user_id: int, project_id: int) -> Optional[Project]:
    proj = db.query(Project).filter(Project.owner_id == user_id, Project.id == project_id).first()
    return proj


def update_project(db: Session, *, proj: Project, name: Optional[str] = None, primary_domain: Optional[str] = None) -> Project:
    if name is not None:
        proj.name = name
    if primary_domain is not None:
        # Allow clearing domain when empty string/None is passed
        primary_domain = primary_domain or None
        if primary_domain:
            nd = normalize_domain(primary_domain)
            # Allow same primary_domain across different projects (exclude self check removed)
            proj.primary_domain = nd
        else:
            proj.primary_domain = None
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj


def archive_project(db: Session, *, proj: Project) -> Project:
    proj.status = "archived"
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj


def count_active_projects_by_user(db: Session, *, user_id: int) -> int:
    return (
        db.query(Project)
        .filter(Project.owner_id == user_id, Project.status == "active")
        .count()
    )




