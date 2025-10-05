"""
Orchestration Bridge Service

Bridges legacy Celery workers to the new DB-backed orchestration system.
Workers call bridge methods to update orchestration state.
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import uuid

from app.core.logging import get_logger
from app.crud import scan_orchestration as scan_crud
from app.models.scan_orchestration import SubtaskStatus, ScanStage
from app.core.canonical_orchestrator import get_orchestrator

logger = get_logger(__name__)


class OrchestrationBridge:
    """Bridge between legacy workers and new orchestration system."""
    
    @staticmethod
    async def on_worker_start(
        db: Session,
        scan_id: str,
        worker_type: str,
        worker_id: Optional[str] = None,
        worker_node: Optional[str] = None
    ) -> bool:
        """
        Called when a worker starts processing.
        
        Args:
            db: Database session
            scan_id: Scan identifier
            worker_type: Type of worker (e.g., "crawl_discovery", "pagespeed")
            worker_id: Optional worker identifier
            worker_node: Optional worker node identifier
            
        Returns:
            True if orchestration updated, False otherwise
        """
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            if not orchestration:
                logger.debug(f"No orchestration found for scan {scan_id}")
                return False
            
            # Find matching subtask by type
            subtasks = scan_crud.get_orchestration_subtasks(db, orchestration.id)
            subtask = next(
                (s for s in subtasks if s.subtask_type == worker_type and s.status == SubtaskStatus.PENDING),
                None
            )
            
            if not subtask:
                # Stage-level worker (e.g., aggregation/ai_enrichment/scoring) with no direct subtask mapping.
                # Log a generic start event and proceed.
                scan_crud.create_stage_log(
                    db=db,
                    orchestration_id=orchestration.id,
                    to_stage=orchestration.current_stage,
                    event_type="worker_started",
                    message=f"Worker started: {worker_type}",
                    worker_id=worker_id,
                )
                logger.info(
                    f"Worker started (no-subtask) for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "worker_type": worker_type,
                        "worker_id": worker_id,
                    },
                )
                return True
            
            # Update subtask status to RUNNING
            scan_crud.update_subtask_status(
                db=db,
                subtask_id=subtask.id,
                status=SubtaskStatus.RUNNING,
                worker_id=worker_id or "unknown",
                worker_node=worker_node,
                started_at=datetime.utcnow(),
                progress_percentage=0.0
            )
            
            # Log the start
            scan_crud.create_stage_log(
                db=db,
                orchestration_id=orchestration.id,
                to_stage=orchestration.current_stage,
                event_type="subtask_started",
                subtask_id=subtask.id,
                worker_id=worker_id,
                message=f"Worker started: {subtask.subtask_name}"
            )
            
            logger.info(
                f"Worker started for scan {scan_id}",
                extra={
                    "scan_id": scan_id,
                    "worker_type": worker_type,
                    "subtask_id": str(subtask.id),
                    "worker_id": worker_id
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle worker start: {str(e)}", exc_info=True)
            return False
    
    @staticmethod
    async def on_worker_complete(
        db: Session,
        scan_id: str,
        worker_type: str,
        results: Dict[str, Any],
        credits_consumed: int = 0,
        api_calls_made: int = 0,
        artifacts: Optional[list] = None
    ) -> bool:
        """
        Called when a worker completes successfully.
        
        Args:
            db: Database session
            scan_id: Scan identifier
            worker_type: Type of worker
            results: Worker results dictionary
            credits_consumed: Credits consumed by worker
            api_calls_made: Number of API calls made
            artifacts: Optional list of artifacts generated
            
        Returns:
            True if orchestration updated, False otherwise
        """
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            if not orchestration:
                logger.debug(f"No orchestration found for scan {scan_id}")
                return False
            
            # Find matching subtask
            subtasks = scan_crud.get_orchestration_subtasks(db, orchestration.id)
            subtask = next(
                (s for s in subtasks if s.subtask_type == worker_type and s.status == SubtaskStatus.RUNNING),
                None
            )
            
            if not subtask:
                # Stage-level worker completion; log and still drive advancement.
                scan_crud.create_stage_log(
                    db=db,
                    orchestration_id=orchestration.id,
                    to_stage=orchestration.current_stage,
                    event_type="worker_completed",
                    message=f"Worker completed: {worker_type}",
                )
                # Update progress and check advancement
                orchestrator = get_orchestrator(db)
                await orchestrator.update_orchestration_progress(orchestration.id)
                await orchestrator.check_stage_advancement(orchestration.id)
                logger.info(
                    f"Worker completed (no-subtask) for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "worker_type": worker_type,
                    },
                )
                return True
            
            # Mark subtask as completed
            scan_crud.complete_subtask(
                db=db,
                subtask_id=subtask.id,
                results=results,
                artifacts_generated=artifacts or [],
                credits_consumed=credits_consumed,
                api_calls_made=api_calls_made,
                completed_at=datetime.utcnow()
            )
            
            # Create artifacts if provided
            if artifacts:
                for artifact in artifacts:
                    try:
                        scan_crud.create_artifact(
                            db=db,
                            orchestration_id=orchestration.id,
                            subtask_id=subtask.id,
                            artifact_type=artifact.get("type", "unknown"),
                            artifact_name=artifact.get("name", ""),
                            artifact_key=artifact.get("key", str(uuid.uuid4())),
                            file_path=artifact.get("file_path"),
                            file_size_bytes=artifact.get("file_size"),
                            mime_type=artifact.get("mime_type"),
                            storage_uri=artifact.get("storage_uri"),
                            artifact_metadata=artifact.get("metadata", {})
                        )
                    except Exception as e:
                        logger.warning(f"Failed to create artifact: {str(e)}")
            
            # Log completion
            scan_crud.create_stage_log(
                db=db,
                orchestration_id=orchestration.id,
                to_stage=orchestration.current_stage,
                event_type="subtask_completed",
                subtask_id=subtask.id,
                message=f"Worker completed: {subtask.subtask_name}"
            )
            
            logger.info(
                f"Worker completed for scan {scan_id}",
                extra={
                    "scan_id": scan_id,
                    "worker_type": worker_type,
                    "subtask_id": str(subtask.id),
                    "credits_consumed": credits_consumed
                }
            )
            
            # Update orchestration progress
            orchestrator = get_orchestrator(db)
            await orchestrator.update_orchestration_progress(orchestration.id)
            
            # Check if should advance stage
            await orchestrator.check_stage_advancement(orchestration.id)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle worker complete: {str(e)}", exc_info=True)
            return False
    
    @staticmethod
    async def on_worker_fail(
        db: Session,
        scan_id: str,
        worker_type: str,
        error: Exception,
        error_details: Optional[Dict[str, Any]] = None,
        retryable: bool = True
    ) -> bool:
        """
        Called when a worker fails.
        
        Args:
            db: Database session
            scan_id: Scan identifier
            worker_type: Type of worker
            error: Exception that caused failure
            error_details: Optional additional error details
            retryable: Whether the failure is retryable
            
        Returns:
            True if orchestration updated, False otherwise
        """
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            if not orchestration:
                logger.debug(f"No orchestration found for scan {scan_id}")
                return False
            
            # Find matching subtask
            subtasks = scan_crud.get_orchestration_subtasks(db, orchestration.id)
            subtask = next(
                (s for s in subtasks if s.subtask_type == worker_type and s.status == SubtaskStatus.RUNNING),
                None
            )
            
            if not subtask:
                # Stage-level worker failure; log a generic event and still evaluate orchestration state
                error_dict: Dict[str, Any] = {
                    "error_type": type(error).__name__,
                    "error_message": str(error),
                    "retryable": retryable,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                try:
                    if error_details:
                        error_dict.update(error_details)
                except Exception:
                    pass
                scan_crud.create_stage_log(
                    db=db,
                    orchestration_id=orchestration.id,
                    to_stage=orchestration.current_stage,
                    event_type="worker_failed",
                    event_data=error_dict,
                    message=f"Worker failed: {worker_type}"
                )
                orchestrator = get_orchestrator(db)
                await orchestrator.update_orchestration_progress(orchestration.id)
                await orchestrator.check_orchestration_failure(orchestration.id)
                logger.error(
                    f"Worker failed (no-subtask) for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "worker_type": worker_type,
                        "error": str(error)
                    }
                )
                return True
            
            # Prepare error details
            error_dict = error_details or {}
            error_dict.update({
                "error_type": type(error).__name__,
                "error_message": str(error),
                "retryable": retryable,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Check if should retry
            should_retry = (
                retryable and
                subtask.retry_count < subtask.max_retries
            )
            
            if should_retry:
                # Retry the subtask
                scan_crud.retry_subtask(
                    db=db,
                    subtask_id=subtask.id,
                    error_details=error_dict
                )
                
                # Log retry
                scan_crud.create_stage_log(
                    db=db,
                    orchestration_id=orchestration.id,
                    to_stage=orchestration.current_stage,
                    event_type="subtask_retry",
                    subtask_id=subtask.id,
                    message=f"Worker retry {subtask.retry_count + 1}/{subtask.max_retries}: {subtask.subtask_name}"
                )
                
                logger.info(
                    f"Worker will retry for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "worker_type": worker_type,
                        "subtask_id": str(subtask.id),
                        "retry_count": subtask.retry_count + 1
                    }
                )
            else:
                # Mark as permanently failed
                scan_crud.fail_subtask(
                    db=db,
                    subtask_id=subtask.id,
                    error_details=error_dict
                )
                
                # Log failure
                scan_crud.create_stage_log(
                    db=db,
                    orchestration_id=orchestration.id,
                    to_stage=orchestration.current_stage,
                    event_type="subtask_failed",
                    subtask_id=subtask.id,
                    event_data=error_dict,
                    message=f"Worker failed: {subtask.subtask_name}"
                )
                
                logger.error(
                    f"Worker failed for scan {scan_id}",
                    extra={
                        "scan_id": scan_id,
                        "worker_type": worker_type,
                        "subtask_id": str(subtask.id),
                        "error": str(error)
                    }
                )
                
                # Update orchestration progress
                orchestrator = get_orchestrator(db)
                await orchestrator.update_orchestration_progress(orchestration.id)
                
                # Check if orchestration should fail
                await orchestrator.check_orchestration_failure(orchestration.id)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle worker failure: {str(e)}", exc_info=True)
            return False
    
    @staticmethod
    async def on_worker_progress(
        db: Session,
        scan_id: str,
        worker_type: str,
        progress_percentage: float,
        message: Optional[str] = None
    ) -> bool:
        """
        Called when a worker reports progress.
        
        Args:
            db: Database session
            scan_id: Scan identifier
            worker_type: Type of worker
            progress_percentage: Progress percentage (0-100)
            message: Optional progress message
            
        Returns:
            True if orchestration updated, False otherwise
        """
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            if not orchestration:
                return False
            
            # Find matching subtask
            subtasks = scan_crud.get_orchestration_subtasks(db, orchestration.id)
            subtask = next(
                (s for s in subtasks if s.subtask_type == worker_type and s.status == SubtaskStatus.RUNNING),
                None
            )
            
            if not subtask:
                return False
            
            # Update subtask progress
            scan_crud.update_subtask_status(
                db=db,
                subtask_id=subtask.id,
                status=SubtaskStatus.RUNNING,
                progress_percentage=min(progress_percentage, 99.0)  # Never 100% until complete
            )
            
            # Update orchestration progress
            orchestrator = get_orchestrator(db)
            await orchestrator.update_orchestration_progress(orchestration.id)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle worker progress: {str(e)}", exc_info=True)
            return False
