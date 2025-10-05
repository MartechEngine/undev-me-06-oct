from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.models.project import Project


class ProjectContextService:
    """Provide cached project domain context and handle invalidation + SSE fan-out."""

    def __init__(
        self,
        db: Session,
        *,
        sse_manager_instance = sse_manager,
    ) -> None:
        self.db = db
        self._sse_manager = sse_manager_instance

    def snapshot_context(self, project: Project) -> Dict[str, Any]:
        domains = [
            {
                "id": domain.id,
                "domain": domain.domain,
                "type": domain.type.value if hasattr(domain.type, "value") else domain.type,
                "is_primary": domain.is_primary,
                "validation_state": domain.validation_state,
            }
            for domain in project.domains or []
        ]
        return {
            "project_id": project.id,
            "primary_domain_id": project.primary_domain_id,
            "primary_domain": project.primary_domain,
            "domains": domains,
        }

    def invalidate_project(self, project_id: int, *, project: Optional[Project] = None) -> None:
        if project is None:
            project = self.db.query(Project).filter(Project.id == project_id).first()
            if not project:
                return
        snapshot = self.snapshot_context(project)
        self._publish_async(
            project_id=project_id,
            payload={
                "event": "PROJECT_CONTEXT_REFRESH",
                "context": snapshot,
            },
        )

    def _publish_async(self, *, project_id: int, payload: Dict[str, Any]) -> None:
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
                data=payload,
                privacy_level=PrivacyLevel.INTERNAL,
            )
        )
