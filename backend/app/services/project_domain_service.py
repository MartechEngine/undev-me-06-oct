from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_domain import (
    ProjectDomain,
    ProjectDomainType,
    DomainValidationState,
)
from app.models.project_event import ProjectEvent
from app.services.domain_normalize import normalize_domain

if False:  # typing imports
    from app.services.project_context_service import ProjectContextService
    from app.services.project_event_service import ProjectEventService

MAX_COMPETITOR_DOMAINS = 4


class ProjectDomainService:
    """Manage primary and competitor domains for a project."""

    def __init__(
        self,
        db: Session,
        *,
        event_service: "ProjectEventService" | None = None,
        context_service: "ProjectContextService" | None = None,
    ):
        self.db = db
        self.event_service = event_service
        self.context_service = context_service

    def list_domains(self, project_id: int) -> List[ProjectDomain]:
        return (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project_id)
            .order_by(ProjectDomain.type.desc(), ProjectDomain.position.asc(), ProjectDomain.id.asc())
            .all()
        )

    def add_domain(
        self,
        *,
        project: Project,
        domain: str,
        domain_type: ProjectDomainType,
        position: Optional[int] = None,
        integrations: Optional[dict] = None,
    ) -> ProjectDomain:
        normalized = normalize_domain(domain)

        if not isinstance(domain_type, ProjectDomainType):
            try:
                domain_type = ProjectDomainType(domain_type)  # type: ignore[arg-type]
            except ValueError as exc:  # pragma: no cover
                raise ValueError("INVALID_DOMAIN_TYPE") from exc

        # Uniqueness per project
        exists = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.domain == normalized)
            .first()
        )
        if exists:
            raise ValueError("DOMAIN_ALREADY_EXISTS")

        # Competitor limit enforcement
        if domain_type == ProjectDomainType.COMPETITOR:
            competitor_count = (
                self.db.query(ProjectDomain)
                .filter(
                    ProjectDomain.project_id == project.id,
                    # Compare using the underlying enum VALUE to ensure the DB sees 'competitor'
                    # (the enum label), not the Python enum NAME 'COMPETITOR'.
                    ProjectDomain.type == ProjectDomainType.COMPETITOR.value,
                )
                .count()
            )
            if competitor_count >= MAX_COMPETITOR_DOMAINS:
                raise ValueError("COMPETITOR_LIMIT_REACHED")

        is_primary = domain_type == ProjectDomainType.PRIMARY

        demoted_primary: ProjectDomain | None = None
        if is_primary:
            demoted_primary = (
                self.db.query(ProjectDomain)
                .filter(ProjectDomain.project_id == project.id, ProjectDomain.is_primary.is_(True))
                .first()
            )
            if demoted_primary:
                demoted_primary.is_primary = False
                demoted_primary.type = ProjectDomainType.COMPETITOR.value

        entity = ProjectDomain(
            project_id=project.id,
            domain=normalized,
            type=domain_type.value if isinstance(domain_type, ProjectDomainType) else str(domain_type),
            position=position or 0,
            is_primary=is_primary,
            validation_state=DomainValidationState.PENDING.value,
            integrations=integrations or {},
        )
        self.db.add(entity)
        self.db.flush()

        if is_primary:
            project.primary_domain_id = entity.id
            project.primary_domain = normalized

        self._record_event(
            project_id=project.id,
            event_type="DOMAIN_ADDED" if not is_primary else "DOMAIN_PRIMARY_SET",
            payload={
                "domain_id": entity.id,
                "domain": normalized,
                "type": domain_type.value,
            },
        )

        if demoted_primary:
            self._record_event(
                project_id=project.id,
                event_type="DOMAIN_DEMOTED",
                payload={"domain_id": demoted_primary.id, "domain": demoted_primary.domain},
            )

        self.db.commit()
        self.db.refresh(entity)
        self.db.refresh(project)

        self._refresh_context(project.id)
        return entity

    def remove_domain(self, *, project: Project, domain_id: int) -> None:
        entity = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.id == domain_id)
            .first()
        )
        if not entity:
            raise ValueError("DOMAIN_NOT_FOUND")

        was_primary = entity.is_primary

        self.db.delete(entity)
        self.db.flush()

        if was_primary:
            project.primary_domain_id = None
            project.primary_domain = None

        self._record_event(
            project_id=project.id,
            event_type="DOMAIN_REMOVED",
            payload={"domain_id": domain_id, "domain": entity.domain, "was_primary": was_primary},
        )

        self.db.commit()
        self.db.refresh(project)

        self._refresh_context(project.id)

    def promote_to_primary(self, *, project: Project, domain_id: int) -> ProjectDomain:
        domain = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.id == domain_id)
            .first()
        )
        if not domain:
            raise ValueError("DOMAIN_NOT_FOUND")

        if domain.is_primary:
            return domain

        current_primary = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.is_primary.is_(True))
            .first()
        )
        if current_primary:
            current_primary.is_primary = False
            current_primary.type = ProjectDomainType.COMPETITOR.value

        domain.is_primary = True
        domain.type = ProjectDomainType.PRIMARY.value
        project.primary_domain_id = domain.id
        project.primary_domain = domain.domain

        self._record_event(
            project_id=project.id,
            event_type="DOMAIN_PROMOTED",
            payload={"domain_id": domain.id, "domain": domain.domain},
        )

        if current_primary:
            self._record_event(
                project_id=project.id,
                event_type="DOMAIN_DEMOTED",
                payload={"domain_id": current_primary.id, "domain": current_primary.domain},
            )

        self.db.commit()
        self.db.refresh(domain)
        self.db.refresh(project)

        self._refresh_context(project.id)
        return domain

    def update_integrations(
        self,
        *,
        project: Project,
        domain_id: int,
        integrations: dict,
    ) -> ProjectDomain:
        domain = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.id == domain_id)
            .first()
        )
        if not domain:
            raise ValueError("DOMAIN_NOT_FOUND")

        domain.integrations = integrations
        self._record_event(
            project_id=project.id,
            event_type="DOMAIN_INTEGRATIONS_UPDATED",
            payload={"domain_id": domain.id, "integrations": integrations},
        )
        self.db.commit()
        self.db.refresh(domain)

        self._refresh_context(project.id)
        return domain

    def update_position(
        self,
        *,
        project: Project,
        domain_id: int,
        position: int,
    ) -> ProjectDomain:
        domain = (
            self.db.query(ProjectDomain)
            .filter(ProjectDomain.project_id == project.id, ProjectDomain.id == domain_id)
            .first()
        )
        if not domain:
            raise ValueError("DOMAIN_NOT_FOUND")

        domain.position = position
        self.db.add(domain)
        self._record_event(
            project_id=project.id,
            event_type="DOMAIN_REORDERED",
            payload={"domain_id": domain.id, "position": position},
        )
        self.db.commit()
        self.db.refresh(domain)

        self._refresh_context(project.id)
        return domain

    def suggest_competitors(self, *, project: Project, limit: int = 4) -> List[dict]:
        """Return AI-suggested competitor domains (placeholder implementation)."""

        existing_domains = {d.domain for d in project.domains or []}
        suggestions = []
        seed_candidates = [
            {"domain": f"competitor{idx}.{project.primary_domain or 'example.com'}", "confidence": 0.75 + idx * 0.05}
            for idx in range(1, 6)
        ]
        for candidate in seed_candidates:
            if candidate["domain"] in existing_domains:
                continue
            suggestions.append(candidate)
            if len(suggestions) >= limit:
                break
        return suggestions

    def _record_event(self, *, project_id: int, event_type: str, payload: dict) -> None:
        if self.event_service:
            self.event_service.record_event(project_id=project_id, event_type=event_type, payload=payload)
        else:
            event = ProjectEvent(
                project_id=project_id,
                event_type=event_type,
                payload=payload,
            )
            self.db.add(event)
            self.db.flush()

    def _refresh_context(self, project_id: int) -> None:
        if self.context_service:
            self.context_service.invalidate_project(project_id)
