"""
Canonical Orchestrator - Unified Interface

This module provides a unified interface to the canonical DB-backed orchestration service.
All scan orchestration should go through this interface to ensure consistency.
"""
from __future__ import annotations

from typing import Dict, Any, List, Optional, Union
from sqlalchemy.orm import Session
from app.services.scan_orchestration_service import ScanOrchestrationService
from app.models.scan_orchestration import ScanOrchestration, ScanStage
from app.core.logging import get_logger
from uuid import UUID

logger = get_logger(__name__)


class CanonicalOrchestrator:
    """
    Canonical orchestrator that delegates to the DB-backed service.
    This provides a stable interface while allowing the underlying implementation to evolve.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self._service = ScanOrchestrationService(db)
    
    async def create_scan(
        self,
        project_id: int,
        user_id: int,
        scan_type: str,
        target_url: str,
        scan_config: Optional[Dict[str, Any]] = None,
        priority: int = 5
    ) -> ScanOrchestration:
        """Create a new scan orchestration."""
        logger.info(f"Creating scan orchestration for project {project_id}, type {scan_type}")
        return await self._service.create_scan_orchestration(
            project_id=project_id,
            user_id=user_id,
            scan_type=scan_type,
            target_url=target_url,
            scan_config=scan_config,
            priority=priority
        )
    
    async def get_scan_status(self, scan_id: str) -> Optional[ScanOrchestration]:
        """Get scan orchestration status."""
        return await self._service.get_scan_orchestration(scan_id)
    
    async def transition_stage(
        self,
        *,
        orchestration_id: UUID,
        new_stage: Union[str, ScanStage],
        reason: Optional[str] = None,
        event_data: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Transition orchestration to a new stage via the service.
        Accepts either a ScanStage enum or its string value.
        """
        # Normalize stage to enum when possible
        try:
            if not isinstance(new_stage, ScanStage):
                new_stage = ScanStage(str(new_stage))
        except Exception:
            # Leave as-is; service will validate
            pass
        return await self._service.transition_stage(
            orchestration_id=orchestration_id,
            new_stage=new_stage,
            reason=reason,
            event_data=event_data,
        )
    
    async def advance_scan_stage(self, scan_id: str, stage_data: Optional[Dict[str, Any]] = None) -> bool:
        """Advance scan to next stage."""
        return await self._service.advance_stage(scan_id, stage_data)
    
    async def cancel_scan(self, scan_id: str, reason: str = "User requested") -> bool:
        """Cancel a running scan."""
        return await self._service.cancel_scan(scan_id, reason)
    
    async def get_project_scans(self, project_id: int, limit: int = 50) -> List[ScanOrchestration]:
        """Get recent scans for a project."""
        return await self._service.get_project_scans(project_id, limit)

    # --- Orchestration maintenance helpers (used by workers/bridge) ---
    async def update_orchestration_progress(self, orchestration_id: UUID) -> None:
        await self._service._update_orchestration_progress(orchestration_id)

    async def check_stage_advancement(self, orchestration_id: UUID) -> None:
        await self._service._check_stage_advancement(orchestration_id)

    async def check_orchestration_failure(self, orchestration_id: UUID) -> None:
        await self._service._check_orchestration_failure(orchestration_id)


def get_orchestrator(db: Session) -> CanonicalOrchestrator:
    """Get the canonical orchestrator instance."""
    return CanonicalOrchestrator(db)
