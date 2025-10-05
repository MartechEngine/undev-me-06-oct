from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel
from app.models.project_event import ProjectEvent


class ProjectEventService:
    """Persist project-scoped events and optionally broadcast them over SSE."""

    def __init__(
        self,
        db: Session,
        *,
        sse_manager_instance = sse_manager,
    ) -> None:
        self.db = db
        self._sse_manager = sse_manager_instance

    def record_event(
        self,
        *,
        project_id: int,
        event_type: str,
        payload: Dict[str, Any],
        publish: bool = True,
        sse_event_type: SSEEventType = SSEEventType.PROGRESS_UPDATE,
        privacy_level: PrivacyLevel = PrivacyLevel.INTERNAL,
        correlation_id: Optional[str] = None,
    ) -> ProjectEvent:
        event = ProjectEvent(
            project_id=project_id,
            event_type=event_type,
            payload=payload,
        )
        self.db.add(event)
        self.db.flush()

        if publish and self._sse_manager:
            self._publish_async(
                project_id=project_id,
                sse_event_type=sse_event_type,
                privacy_level=privacy_level,
                payload={
                    "event_id": event.id,
                    "event_type": event_type,
                    "payload": payload,
                },
                correlation_id=correlation_id,
            )

        return event

    def _publish_async(
        self,
        *,
        project_id: int,
        sse_event_type: SSEEventType,
        privacy_level: PrivacyLevel,
        payload: Dict[str, Any],
        correlation_id: Optional[str],
    ) -> None:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return

        loop.create_task(
            self._sse_manager.publish_event(
                project_id=project_id,
                event_type=sse_event_type,
                data=payload,
                correlation_id=correlation_id,
                privacy_level=privacy_level,
            )
        )
