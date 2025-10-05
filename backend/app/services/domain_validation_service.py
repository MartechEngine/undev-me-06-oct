from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.models.domain_validation_result import DomainValidationResult
from app.models.project import Project
from app.models.project_domain import ProjectDomain
from app.services.domain_normalize import normalize_domain

if False:  # typing imports
    from app.services.project_event_service import ProjectEventService
    from app.services.project_context_service import ProjectContextService


class DomainValidationService:
    def __init__(
        self,
        db: Session,
        *,
        event_service: "ProjectEventService" | None = None,
        context_service: "ProjectContextService" | None = None,
        sse_manager_instance = sse_manager,
    ) -> None:
        self.db = db
        self.event_service = event_service
        self.context_service = context_service
        self._sse_manager = sse_manager_instance

    def queue_validation(
        self,
        *,
        project: Project,
        domain: ProjectDomain,
        method: str = "auto",
        message: str = "Validation queued",
        checks: Optional[Dict[str, Any]] = None,
    ) -> DomainValidationResult:
        method = (method or "auto").lower()
        if method not in {"auto", "dns", "http", "ssl", "content"}:
            method = "auto"

        row = DomainValidationResult(
            project_id=project.id,
            domain_id=domain.id,
            method=method,
            status="queued",
            message=message,
            checks=checks or {},
        )
        self.db.add(row)
        self.db.flush()

        payload = {
            "domain_id": domain.id,
            "domain": domain.domain,
            "method": method,
            "status": row.status,
            "result_id": row.id,
        }

        if self.event_service:
            self.event_service.record_event(
                project_id=project.id,
                event_type="DOMAIN_VALIDATION_QUEUED",
                payload=payload,
                publish=False,
            )

        self._publish_sse(project_id=project.id, data={**payload, "timestamp": datetime.now(timezone.utc).isoformat()})

        if self.context_service:
            self.context_service.invalidate_project(project.id, project=project)

        return row

    def queue_primary_validation(
        self,
        *,
        project: Project,
        primary_domain: str,
        method: str = "auto",
    ) -> DomainValidationResult:
        normalized = normalize_domain(primary_domain)
        domain = next((d for d in project.domains if d.domain == normalized), None)
        if domain is None:
            raise ValueError("PRIMARY_DOMAIN_NOT_ATTACHED")
        return self.queue_validation(project=project, domain=domain, method=method)

    def _publish_sse(self, *, project_id: int, data: Dict[str, Any]) -> None:
        if not self._sse_manager:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(
            self._sse_manager.publish_event(
                project_id=project_id,
                event_type=SSEEventType.PROGRESS_UPDATE,
                data={"type": "DOMAIN_VALIDATION", **data},
                privacy_level=PrivacyLevel.INTERNAL,
            )
        )
