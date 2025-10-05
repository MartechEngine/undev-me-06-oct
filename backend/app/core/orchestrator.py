"""
Scan Orchestrator - 7-Stage State Machine (DEPRECATED)

⚠️ DEPRECATED: This in-memory orchestrator is deprecated in favor of the DB-backed
ScanOrchestrationService in app.services.scan_orchestration_service.

Use ScanOrchestrationService for all new implementations.
This module is kept for backward compatibility and testing only.
"""
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import uuid
from dataclasses import dataclass

from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)


class ScanState(str, Enum):
    """7-stage scan processing states."""
    QUEUED = "queued"
    RESERVING_CREDITS = "reserving_credits"
    RUNNING_SUBTASKS = "running_subtasks"
    AGGREGATING = "aggregating"
    AI_ENRICHMENT = "ai_enrichment"
    SCORING = "scoring"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class SubtaskState(str, Enum):
    """Subtask processing states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class Subtask:
    """Represents a scan subtask."""
    id: str
    name: str
    type: str
    estimated_credits: int
    state: SubtaskState = SubtaskState.PENDING
    actual_credits: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    result_data: Optional[Dict[str, Any]] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class ScanExecution:
    """Represents a scan execution context."""
    scan_id: str
    project_id: int
    user_id: int
    scan_type: str
    state: ScanState
    subtasks: List[Subtask]
    total_estimated_credits: int
    total_actual_credits: int = 0
    credits_reserved: int = 0
    reservation_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    correlation_id: str = None
    
    def __post_init__(self):
        if not self.correlation_id:
            self.correlation_id = str(uuid.uuid4())


class ScanOrchestrator:
    """
    7-stage scan orchestrator with state machine, credit reservations,
    and real-time progress tracking via SSE.
    """
    
    def __init__(self):
        self.active_scans: Dict[str, ScanExecution] = {}
        self.subtask_handlers: Dict[str, Callable] = {}
        self.max_concurrent_scans = getattr(settings, 'SCAN_MAX_CONCURRENT_SUBTASKS', 5)
        self.subtask_timeout = getattr(settings, 'SCAN_SUBTASK_TIMEOUT_SECONDS', 1800)
        
    def register_subtask_handler(self, subtask_type: str, handler: Callable):
        """Register a handler for a specific subtask type."""
        self.subtask_handlers[subtask_type] = handler
        logger.info(f"Registered subtask handler: {subtask_type}")
    
    async def start_scan(
        self,
        scan_id: str,
        project_id: int,
        user_id: int,
        scan_type: str,
        subtasks: List[Dict[str, Any]]
    ) -> ScanExecution:
        """Start a new scan execution."""
        
        # Create subtask objects
        scan_subtasks = []
        total_credits = 0
        
        for subtask_data in subtasks:
            subtask = Subtask(
                id=str(uuid.uuid4()),
                name=subtask_data["name"],
                type=subtask_data["type"],
                estimated_credits=subtask_data.get("estimated_credits", 0),
                max_retries=subtask_data.get("max_retries", 3)
            )
            scan_subtasks.append(subtask)
            total_credits += subtask.estimated_credits
        
        # Create scan execution
        execution = ScanExecution(
            scan_id=scan_id,
            project_id=project_id,
            user_id=user_id,
            scan_type=scan_type,
            state=ScanState.QUEUED,
            subtasks=scan_subtasks,
            total_estimated_credits=total_credits,
            started_at=datetime.utcnow()
        )
        
        self.active_scans[scan_id] = execution
        
        # Publish scan started event
        await sse_manager.publish_event(
            project_id=project_id,
            event_type=SSEEventType.SCAN_STARTED,
            data={
                "scan_id": scan_id,
                "scan_type": scan_type,
                "estimated_credits": total_credits,
                "subtask_count": len(scan_subtasks),
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
        
        # Start processing asynchronously
        asyncio.create_task(self._process_scan(execution))
        
        return execution
    
    async def _process_scan(self, execution: ScanExecution):
        """Process scan through all stages."""
        try:
            await self._transition_to_state(execution, ScanState.RESERVING_CREDITS)
            await self._reserve_credits(execution)
            
            await self._transition_to_state(execution, ScanState.RUNNING_SUBTASKS)
            await self._run_subtasks(execution)
            
            await self._transition_to_state(execution, ScanState.AGGREGATING)
            await self._aggregate_results(execution)
            
            await self._transition_to_state(execution, ScanState.AI_ENRICHMENT)
            await self._ai_enrichment(execution)
            
            await self._transition_to_state(execution, ScanState.SCORING)
            await self._calculate_scores(execution)
            
            await self._transition_to_state(execution, ScanState.COMPLETED)
            await self._complete_scan(execution)
            
        except Exception as e:
            logger.error(f"Scan {execution.scan_id} failed: {str(e)}")
            execution.error_message = str(e)
            await self._transition_to_state(execution, ScanState.FAILED)
            await self._handle_scan_failure(execution)
        finally:
            # Cleanup
            self.active_scans.pop(execution.scan_id, None)
    
    async def _transition_to_state(self, execution: ScanExecution, new_state: ScanState):
        """Transition scan to new state with SSE notification."""
        old_state = execution.state
        execution.state = new_state
        
        logger.info(f"Scan {execution.scan_id} transitioned: {old_state} -> {new_state}")
        
        # Publish state change event
        await sse_manager.publish_event(
            project_id=execution.project_id,
            event_type=SSEEventType.STAGE_CHANGED,
            data={
                "scan_id": execution.scan_id,
                "old_state": old_state,
                "new_state": new_state,
                "timestamp": datetime.utcnow().isoformat(),
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
    
    async def _reserve_credits(self, execution: ScanExecution):
        """Reserve credits for scan execution."""
        # This would integrate with the credit service
        # For now, simulate credit reservation
        execution.credits_reserved = execution.total_estimated_credits
        execution.reservation_id = str(uuid.uuid4())
        
        await sse_manager.publish_event(
            project_id=execution.project_id,
            event_type=SSEEventType.CREDIT_RESERVED,
            data={
                "scan_id": execution.scan_id,
                "credits_reserved": execution.credits_reserved,
                "reservation_id": execution.reservation_id,
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
    
    async def _run_subtasks(self, execution: ScanExecution):
        """Run all subtasks with concurrency control."""
        semaphore = asyncio.Semaphore(self.max_concurrent_scans)
        
        async def run_subtask(subtask: Subtask):
            async with semaphore:
                await self._execute_subtask(execution, subtask)
        
        # Run subtasks concurrently
        tasks = [run_subtask(subtask) for subtask in execution.subtasks]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _execute_subtask(self, execution: ScanExecution, subtask: Subtask):
        """Execute a single subtask."""
        subtask.state = SubtaskState.RUNNING
        subtask.started_at = datetime.utcnow()
        
        await sse_manager.publish_event(
            project_id=execution.project_id,
            event_type=SSEEventType.SUBTASK_STARTED,
            data={
                "scan_id": execution.scan_id,
                "subtask_id": subtask.id,
                "subtask_name": subtask.name,
                "subtask_type": subtask.type,
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
        
        try:
            # Get handler for subtask type
            handler = self.subtask_handlers.get(subtask.type)
            if not handler:
                raise ValueError(f"No handler registered for subtask type: {subtask.type}")
            
            # Execute with timeout
            result = await asyncio.wait_for(
                handler(execution, subtask),
                timeout=self.subtask_timeout
            )
            
            subtask.result_data = result
            subtask.state = SubtaskState.COMPLETED
            subtask.completed_at = datetime.utcnow()
            
            await sse_manager.publish_event(
                project_id=execution.project_id,
                event_type=SSEEventType.SUBTASK_COMPLETED,
                data={
                    "scan_id": execution.scan_id,
                    "subtask_id": subtask.id,
                    "subtask_name": subtask.name,
                    "actual_credits": subtask.actual_credits,
                    "correlation_id": execution.correlation_id
                },
                correlation_id=execution.correlation_id,
                privacy_level=PrivacyLevel.INTERNAL
            )
            
        except asyncio.TimeoutError:
            subtask.state = SubtaskState.FAILED
            subtask.error_message = "Subtask timeout"
            logger.error(f"Subtask {subtask.id} timed out")
            
        except Exception as e:
            subtask.state = SubtaskState.FAILED
            subtask.error_message = str(e)
            logger.error(f"Subtask {subtask.id} failed: {str(e)}")
            
            await sse_manager.publish_event(
                project_id=execution.project_id,
                event_type=SSEEventType.SUBTASK_FAILED,
                data={
                    "scan_id": execution.scan_id,
                    "subtask_id": subtask.id,
                    "subtask_name": subtask.name,
                    "error": str(e),
                    "correlation_id": execution.correlation_id
                },
                correlation_id=execution.correlation_id,
                privacy_level=PrivacyLevel.INTERNAL
            )
        
        # Update total credits consumed
        execution.total_actual_credits += subtask.actual_credits
    
    async def _aggregate_results(self, execution: ScanExecution):
        """Aggregate results from all subtasks."""
        completed_subtasks = [s for s in execution.subtasks if s.state == SubtaskState.COMPLETED]
        failed_subtasks = [s for s in execution.subtasks if s.state == SubtaskState.FAILED]
        
        logger.info(f"Scan {execution.scan_id} aggregation: {len(completed_subtasks)} completed, {len(failed_subtasks)} failed")
        
        # Simulate aggregation delay
        await asyncio.sleep(1)
    
    async def _ai_enrichment(self, execution: ScanExecution):
        """Apply AI enrichment to scan results."""
        logger.info(f"Applying AI enrichment to scan {execution.scan_id}")
        
        # Simulate AI processing delay
        await asyncio.sleep(2)
    
    async def _calculate_scores(self, execution: ScanExecution):
        """Calculate final scores for scan results."""
        logger.info(f"Calculating scores for scan {execution.scan_id}")
        
        # Simulate scoring delay
        await asyncio.sleep(1)
    
    async def _complete_scan(self, execution: ScanExecution):
        """Complete scan execution."""
        execution.completed_at = datetime.utcnow()
        
        # Commit reserved credits
        if execution.reservation_id:
            # This would integrate with credit service to commit reservation
            pass
        
        await sse_manager.publish_event(
            project_id=execution.project_id,
            event_type=SSEEventType.SCAN_COMPLETED,
            data={
                "scan_id": execution.scan_id,
                "total_credits_consumed": execution.total_actual_credits,
                "duration_seconds": (execution.completed_at - execution.started_at).total_seconds(),
                "completed_subtasks": len([s for s in execution.subtasks if s.state == SubtaskState.COMPLETED]),
                "failed_subtasks": len([s for s in execution.subtasks if s.state == SubtaskState.FAILED]),
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
        
        logger.info(f"Scan {execution.scan_id} completed successfully")
    
    async def _handle_scan_failure(self, execution: ScanExecution):
        """Handle scan failure."""
        execution.completed_at = datetime.utcnow()
        
        # Refund reserved credits
        if execution.reservation_id:
            # This would integrate with credit service to refund reservation
            pass
        
        await sse_manager.publish_event(
            project_id=execution.project_id,
            event_type=SSEEventType.SCAN_FAILED,
            data={
                "scan_id": execution.scan_id,
                "error": execution.error_message,
                "credits_refunded": execution.credits_reserved,
                "correlation_id": execution.correlation_id
            },
            correlation_id=execution.correlation_id,
            privacy_level=PrivacyLevel.INTERNAL
        )
    
    async def cancel_scan(self, scan_id: str) -> bool:
        """Cancel an active scan."""
        execution = self.active_scans.get(scan_id)
        if not execution:
            return False
        
        await self._transition_to_state(execution, ScanState.CANCELED)
        
        # Cancel running subtasks
        for subtask in execution.subtasks:
            if subtask.state == SubtaskState.RUNNING:
                subtask.state = SubtaskState.SKIPPED
        
        # Refund credits
        if execution.reservation_id:
            # This would integrate with credit service
            pass
        
        return True
    
    def get_scan_status(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Get current scan status."""
        execution = self.active_scans.get(scan_id)
        if not execution:
            return None
        
        return {
            "scan_id": scan_id,
            "state": execution.state,
            "progress": self._calculate_progress(execution),
            "credits_consumed": execution.total_actual_credits,
            "credits_reserved": execution.credits_reserved,
            "subtasks": [
                {
                    "id": s.id,
                    "name": s.name,
                    "state": s.state,
                    "credits": s.actual_credits
                }
                for s in execution.subtasks
            ]
        }
    
    def _calculate_progress(self, execution: ScanExecution) -> float:
        """Calculate scan progress percentage."""
        if not execution.subtasks:
            return 0.0
        
        completed = len([s for s in execution.subtasks if s.state in [SubtaskState.COMPLETED, SubtaskState.FAILED]])
        return (completed / len(execution.subtasks)) * 100.0


# Global orchestrator instance
scan_orchestrator = ScanOrchestrator()




