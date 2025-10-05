from typing import List, Optional, Tuple
from fastapi import APIRouter, Depends, HTTPException, Path, status, Response, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.core.config import settings
from app.crud import project as project_crud
from app.crud import domain_validation_result as dvr_crud
from app.crud import project_settings as ps_crud
from app.models.user import User
from app.models.project_domain import ProjectDomainType, ProjectDomain
from app.models.domain_validation_result import DomainValidationResult
from app.models.project import Project
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectOut,
    ProjectDomainCreate,
    ProjectDomainUpdate,
    ProjectDomainOut,
    ProjectDomainSuggestionOut,
    ProjectDomainTypeEnum,
    DomainValidationRequest,
    DomainValidationResponse,
)
from app.schemas.project_settings import ProjectSettingsOut, ProjectSettingsUpdate, DEFAULT_SETTINGS
from app.services.project_domain_service import ProjectDomainService
from app.services.project_event_service import ProjectEventService
from app.services.project_context_service import ProjectContextService
from app.services.domain_validation_service import DomainValidationService
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


_ERROR_MAP = {
    # Legacy code; no longer raised by project creation/update. Kept for backward compatibility.
    "DUPLICATE_DOMAIN": (status.HTTP_400_BAD_REQUEST, "Duplicate domain not allowed (legacy). Use a different domain within this project."),
    "INVALID_DOMAIN_CHARS": (status.HTTP_400_BAD_REQUEST, "Domain contains invalid characters"),
    "INVALID_DOMAIN_LABEL": (status.HTTP_400_BAD_REQUEST, "Domain labels must be 1-63 characters"),
    "DOMAIN_TOO_LONG": (status.HTTP_400_BAD_REQUEST, "Domain exceeds maximum length"),
    "DOMAIN_ALREADY_EXISTS": (status.HTTP_400_BAD_REQUEST, "Domain already added to project"),
    "COMPETITOR_LIMIT_REACHED": (status.HTTP_400_BAD_REQUEST, "Competitor domain limit reached"),
    "DOMAIN_NOT_FOUND": (status.HTTP_404_NOT_FOUND, "Domain not found for project"),
}


def _raise_value_error(exc: ValueError) -> None:
    code = exc.args[0] if exc.args else "INVALID_REQUEST"
    status_code, message = _ERROR_MAP.get(code, (status.HTTP_400_BAD_REQUEST, "Invalid request"))
    raise HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _get_owned_project_or_404(db: Session, user: User, project_id: int) -> Project:
    proj = project_crud.get_owned_project(db, user_id=user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj


def _get_project_domain_or_404(db: Session, project_id: int, domain_id: int) -> ProjectDomain:
    domain = (
        db.query(ProjectDomain)
        .filter(ProjectDomain.project_id == project_id, ProjectDomain.id == domain_id)
        .first()
    )
    if not domain:
        raise HTTPException(status_code=404, detail="Domain not found for project")
    return domain


def _build_domain_services(db: Session) -> Tuple[ProjectDomainService, ProjectEventService, ProjectContextService]:
    event_service = ProjectEventService(db)
    context_service = ProjectContextService(db)
    domain_service = ProjectDomainService(db, event_service=event_service, context_service=context_service)
    return domain_service, event_service, context_service


def _map_domain_type(dto_type: ProjectDomainTypeEnum) -> ProjectDomainType:
    return ProjectDomainType.PRIMARY if dto_type == ProjectDomainTypeEnum.primary else ProjectDomainType.COMPETITOR

@router.post("/", response_model=ProjectOut)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Enforce maximum active projects per user
    count_active = project_crud.count_active_projects_by_user(db, user_id=current_user.id)
    if count_active >= settings.MAX_ACTIVE_PROJECTS_PER_USER:
        raise HTTPException(status_code=400, detail=f"Max {settings.MAX_ACTIVE_PROJECTS_PER_USER} active projects per user")
    try:
        proj = project_crud.create_project(db, user_id=current_user.id, name=payload.name, primary_domain=payload.primary_domain)
        return proj
    except ValueError as exc:
        _raise_value_error(exc)


@router.get("/", response_model=List[ProjectOut])
def list_projects(
    include_archived: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = project_crud.list_projects_by_user(db, user_id=current_user.id, include_archived=include_archived)
    return items


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        proj = project_crud.update_project(db, proj=proj, name=payload.name, primary_domain=payload.primary_domain)
        return proj
    except ValueError as exc:
        _raise_value_error(exc)


@router.post("/{project_id}/archive", response_model=ProjectOut)
def archive_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    proj = project_crud.archive_project(db, proj=proj)
    return proj


@router.post("/{project_id}/validate-domain", response_model=DomainValidationResponse)
def validate_domain(
    project_id: int,
    payload: DomainValidationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Initiate domain validation for a project. Normalizes domain if provided.

    Returns the queued validation record and emits an SSE PROGRESS_UPDATE event.
    """
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    # Normalize/assign primary_domain if provided
    if payload.primary_domain is not None:
        try:
            proj = project_crud.update_project(db, proj=proj, primary_domain=payload.primary_domain)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid domain: {str(e)}")

    if not proj.primary_domain:
        raise HTTPException(status_code=400, detail="No primary_domain set for project and none provided")

    method = payload.method or "auto"

    domain_service, event_service, context_service = _build_domain_services(db)
    dvs = DomainValidationService(db, event_service=event_service, context_service=context_service)

    # If the request references a specific domain ID use that; otherwise queue against primary
    if payload.domain_id:
        domain = _get_project_domain_or_404(db, project_id, payload.domain_id)
    else:
        domain = (
            db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project_id, ProjectDomain.is_primary.is_(True))
            .first()
        )
        if not domain:
            # Auto-create the primary domain record if missing based on project.primary_domain
            if not proj.primary_domain:
                raise HTTPException(status_code=400, detail="Project has no primary domain to validate")
            try:
                domain = domain_service.add_domain(
                    project=proj,
                    domain=proj.primary_domain,
                    domain_type=ProjectDomainType.PRIMARY,
                    position=0,
                    integrations={},
                )
            except ValueError as exc:
                _raise_value_error(exc)

    row = dvs.queue_validation(project=proj, domain=domain, method=method)

    return DomainValidationResponse(
        id=row.id,
        project_id=project_id,
        domain_id=row.domain_id,
        domain=domain.domain,
        primary_domain=proj.primary_domain,
        method=row.method,
        status=row.status,
        message=row.message,
        checks=row.checks or {},
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("/{project_id}/domain-validation/latest", response_model=DomainValidationResponse)
def get_latest_domain_validation(
    project_id: int = Path(..., description="Project ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = project_crud.get_owned_project(db, user_id=current_user.id, project_id=project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    row = dvr_crud.latest_for_project(db, project_id=project_id)
    if not row:
        raise HTTPException(status_code=404, detail="No domain validation results found")
    # Best-effort fetch of domain string from ProjectDomain
    domain_str: str | None = None
    if getattr(row, "domain_id", None):
        dom = db.query(ProjectDomain).filter(ProjectDomain.id == row.domain_id, ProjectDomain.project_id == project_id).first()
        if dom:
            domain_str = dom.domain
    return DomainValidationResponse(
        id=row.id,
        project_id=project_id,
        domain_id=getattr(row, "domain_id", None),
        domain=domain_str,
        primary_domain=proj.primary_domain,
        method=row.method,
        status=row.status,
        message=row.message,
        checks=row.checks or {},
        created_at=row.created_at,
        updated_at=row.updated_at,
    )



@router.get("/{project_id}/settings", response_model=ProjectSettingsOut)
def get_project_settings(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    row = ps_crud.get_by_project(db, project_id=project_id)
    # Tests expect empty dict by default when no settings are stored
    if row and isinstance(row.settings, dict):
        return ProjectSettingsOut(project_id=project_id, settings=row.settings)
    return ProjectSettingsOut(project_id=project_id, settings={})


@router.patch("/{project_id}/settings", response_model=ProjectSettingsOut)
def update_project_settings(
    project_id: int,
    payload: ProjectSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    row = ps_crud.upsert_merge(db, project_id=project_id, settings=payload.settings or {})
    logger.info(
        "Project settings updated",
        extra={
            "project_id": project_id,
            "setting_keys": sorted((payload.settings or {}).keys()),
        },
    )
    # Return only the stored settings blob (tests assert exact keys set)
    return ProjectSettingsOut(project_id=project_id, settings=row.settings or {})


@router.get("/{project_id}/domains", response_model=List[ProjectDomainOut])
def list_project_domains(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned_project_or_404(db, current_user, project_id)
    domain_service, _, _ = _build_domain_services(db)
    return domain_service.list_domains(project_id=project_id)


@router.post(
    "/{project_id}/domains",
    response_model=ProjectDomainOut,
    status_code=status.HTTP_201_CREATED,
)
def create_project_domain(
    project_id: int,
    payload: ProjectDomainCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    domain_service, _, _ = _build_domain_services(db)
    try:
        created = domain_service.add_domain(
            project=proj,
            domain=payload.domain,
            domain_type=_map_domain_type(payload.type),
            position=payload.position,
            integrations=payload.integrations,
        )
        return created
    except ValueError as exc:
        _raise_value_error(exc)


@router.patch("/{project_id}/domains/{domain_id}", response_model=ProjectDomainOut)
def update_project_domain(
    project_id: int,
    domain_id: int,
    payload: ProjectDomainUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    _get_project_domain_or_404(db, project_id, domain_id)
    domain_service, _, _ = _build_domain_services(db)

    try:
        updated = None
        if payload.integrations is not None:
            updated = domain_service.update_integrations(
                project=proj,
                domain_id=domain_id,
                integrations=payload.integrations,
            )
        if payload.position is not None:
            updated = domain_service.update_position(
                project=proj,
                domain_id=domain_id,
                position=payload.position,
            )
        if payload.promote_to_primary:
            updated = domain_service.promote_to_primary(project=proj, domain_id=domain_id)

        if updated is None:
            updated = _get_project_domain_or_404(db, project_id, domain_id)

        return updated
    except ValueError as exc:
        _raise_value_error(exc)


@router.delete("/{project_id}/domains/{domain_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project_domain(
    project_id: int,
    domain_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    _get_project_domain_or_404(db, project_id, domain_id)
    domain_service, _, _ = _build_domain_services(db)
    try:
        domain_service.remove_domain(project=proj, domain_id=domain_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except ValueError as exc:
        _raise_value_error(exc)


@router.get(
    "/{project_id}/domains/suggestions",
    response_model=List[ProjectDomainSuggestionOut],
)
def suggest_project_domains(
    project_id: int,
    limit: int = Query(4, ge=1, le=10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proj = _get_owned_project_or_404(db, current_user, project_id)
    domain_service, _, _ = _build_domain_services(db)
    suggestions = domain_service.suggest_competitors(project=proj, limit=limit)
    return suggestions
