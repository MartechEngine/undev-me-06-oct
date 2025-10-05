"""
CRUD operations for Scan Orchestration functionality.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, func
from datetime import datetime
import uuid

from app.models.scan_orchestration import (
    ScanOrchestration, ScanSubtask, ScanStageLog, ScanArtifact, ScanDependency,
    ScanStage, SubtaskType, SubtaskStatus
)


def create_orchestration(
    db: Session,
    project_id: int,
    user_id: int,
    scan_id: str,
    scan_type: str,
    target_url: str,
    scan_config: Optional[Dict[str, Any]] = None,
    priority: int = 5,
    estimated_credits: Optional[int] = None,
    estimated_duration_minutes: Optional[int] = None,
    total_subtasks: int = 0
) -> ScanOrchestration:
    """Create a new scan orchestration."""
    orchestration = ScanOrchestration(
        project_id=project_id,
        user_id=user_id,
        scan_id=scan_id,
        scan_type=scan_type,
        target_url=target_url,
        scan_config=scan_config,
        priority=priority,
        estimated_credits=estimated_credits,
        estimated_duration_minutes=estimated_duration_minutes,
        total_subtasks=total_subtasks,
        current_stage=ScanStage.QUEUED,
        stage_history=[{"stage": ScanStage.QUEUED, "timestamp": datetime.utcnow().isoformat()}]
    )
    db.add(orchestration)
    db.commit()
    db.refresh(orchestration)
    return orchestration


def get_orchestration(db: Session, orchestration_id: uuid.UUID) -> Optional[ScanOrchestration]:
    """Get orchestration by ID."""
    return db.query(ScanOrchestration).filter(ScanOrchestration.id == orchestration_id).first()


def get_orchestration_by_scan_id(db: Session, scan_id: str) -> Optional[ScanOrchestration]:
    """Get orchestration by scan ID."""
    return db.query(ScanOrchestration).filter(ScanOrchestration.scan_id == scan_id).first()


def update_orchestration_stage(
    db: Session,
    orchestration_id: uuid.UUID,
    new_stage: str,
    previous_stage: Optional[str] = None
):
    """Update orchestration stage."""
    orchestration = db.query(ScanOrchestration).filter(
        ScanOrchestration.id == orchestration_id
    ).first()
    
    if orchestration:
        orchestration.previous_stage = previous_stage
        orchestration.current_stage = new_stage
        
        # Update stage history
        if not orchestration.stage_history:
            orchestration.stage_history = []
        
        orchestration.stage_history.append({
            "stage": new_stage,
            "timestamp": datetime.utcnow().isoformat(),
            "previous_stage": previous_stage
        })
        
        # Update timing based on stage
        if new_stage == ScanStage.RUNNING_SUBTASKS and not orchestration.started_at:
            orchestration.started_at = datetime.utcnow()
        elif new_stage in [ScanStage.COMPLETED, ScanStage.FAILED, ScanStage.CANCELED]:
            orchestration.completed_at = datetime.utcnow()
            if orchestration.started_at:
                duration = (datetime.utcnow() - orchestration.started_at).total_seconds() / 60
                orchestration.actual_duration_minutes = int(duration)
        
        db.commit()


def update_orchestration(
    db: Session,
    orchestration_id: uuid.UUID,
    update_data: Dict[str, Any]
):
    """Update orchestration with arbitrary data."""
    orchestration = db.query(ScanOrchestration).filter(
        ScanOrchestration.id == orchestration_id
    ).first()
    
    if orchestration:
        for field, value in update_data.items():
            if hasattr(orchestration, field):
                setattr(orchestration, field, value)
        db.commit()


def create_subtask(
    db: Session,
    orchestration_id: uuid.UUID,
    subtask_type: str,
    subtask_name: str,
    subtask_key: str,
    subtask_config: Optional[Dict[str, Any]] = None,
    depends_on: Optional[List[str]] = None,
    execution_order: int = 0,
    can_run_parallel: bool = True,
    timeout_minutes: int = 30,
    max_retries: int = 2
) -> ScanSubtask:
    """Create a new subtask."""
    subtask = ScanSubtask(
        orchestration_id=orchestration_id,
        subtask_type=subtask_type,
        subtask_name=subtask_name,
        subtask_key=subtask_key,
        subtask_config=subtask_config,
        depends_on=depends_on,
        execution_order=execution_order,
        can_run_parallel=can_run_parallel,
        timeout_minutes=timeout_minutes,
        max_retries=max_retries,
        status=SubtaskStatus.PENDING
    )
    db.add(subtask)
    db.commit()
    db.refresh(subtask)
    return subtask


def get_subtask(db: Session, subtask_id: uuid.UUID) -> Optional[ScanSubtask]:
    """Get subtask by ID."""
    return db.query(ScanSubtask).filter(ScanSubtask.id == subtask_id).first()


def get_subtask_by_key(
    db: Session,
    orchestration_id: uuid.UUID,
    subtask_key: str
) -> Optional[ScanSubtask]:
    """Get subtask by key within orchestration."""
    return db.query(ScanSubtask).filter(
        ScanSubtask.orchestration_id == orchestration_id,
        ScanSubtask.subtask_key == subtask_key
    ).first()


def get_orchestration_subtasks(
    db: Session,
    orchestration_id: uuid.UUID,
    status: Optional[SubtaskStatus] = None
) -> List[ScanSubtask]:
    """Get all subtasks for an orchestration."""
    query = db.query(ScanSubtask).filter(ScanSubtask.orchestration_id == orchestration_id)
    
    if status:
        query = query.filter(ScanSubtask.status == status)
    
    return query.order_by(ScanSubtask.execution_order, ScanSubtask.created_at).all()


def update_subtask_status(
    db: Session,
    subtask_id: uuid.UUID,
    status: SubtaskStatus,
    worker_id: Optional[str] = None,
    worker_node: Optional[str] = None,
    started_at: Optional[datetime] = None,
    progress_percentage: Optional[float] = None
):
    """Update subtask status and metadata."""
    subtask = db.query(ScanSubtask).filter(ScanSubtask.id == subtask_id).first()
    
    if subtask:
        subtask.status = status
        if worker_id:
            subtask.worker_id = worker_id
        if worker_node:
            subtask.worker_node = worker_node
        if started_at:
            subtask.started_at = started_at
        if progress_percentage is not None:
            subtask.progress_percentage = progress_percentage
        
        db.commit()


def complete_subtask(
    db: Session,
    subtask_id: uuid.UUID,
    results: Dict[str, Any],
    artifacts_generated: Optional[List[Dict[str, Any]]] = None,
    credits_consumed: int = 0,
    api_calls_made: int = 0,
    completed_at: Optional[datetime] = None
):
    """Complete a subtask with results."""
    subtask = db.query(ScanSubtask).filter(ScanSubtask.id == subtask_id).first()
    
    if subtask:
        subtask.status = SubtaskStatus.COMPLETED
        subtask.subtask_results = results
        subtask.artifacts_generated = artifacts_generated
        subtask.credits_consumed = credits_consumed
        subtask.api_calls_made = api_calls_made
        subtask.completed_at = completed_at or datetime.utcnow()
        subtask.progress_percentage = 100.0
        
        db.commit()


def fail_subtask(
    db: Session,
    subtask_id: uuid.UUID,
    error_details: Dict[str, Any]
):
    """Mark subtask as failed."""
    subtask = db.query(ScanSubtask).filter(ScanSubtask.id == subtask_id).first()
    
    if subtask:
        subtask.status = SubtaskStatus.FAILED
        subtask.error_details = error_details
        subtask.completed_at = datetime.utcnow()
        
        db.commit()


def retry_subtask(
    db: Session,
    subtask_id: uuid.UUID,
    error_details: Dict[str, Any]
):
    """Retry a failed subtask."""
    subtask = db.query(ScanSubtask).filter(ScanSubtask.id == subtask_id).first()
    
    if subtask:
        subtask.status = SubtaskStatus.PENDING
        subtask.retry_count += 1
        subtask.error_details = error_details
        subtask.started_at = None
        subtask.completed_at = None
        subtask.progress_percentage = 0.0
        
        db.commit()


def count_completed_subtasks(db: Session, orchestration_id: uuid.UUID) -> int:
    """Count completed subtasks for an orchestration."""
    return db.query(ScanSubtask).filter(
        ScanSubtask.orchestration_id == orchestration_id,
        ScanSubtask.status == SubtaskStatus.COMPLETED
    ).count()


def count_failed_subtasks(db: Session, orchestration_id: uuid.UUID) -> int:
    """Count failed subtasks for an orchestration."""
    return db.query(ScanSubtask).filter(
        ScanSubtask.orchestration_id == orchestration_id,
        ScanSubtask.status == SubtaskStatus.FAILED
    ).count()


def count_critical_failed_subtasks(db: Session, orchestration_id: uuid.UUID) -> int:
    """Count critical failed subtasks (those that cause orchestration failure)."""
    # For now, consider crawl_discovery and technical_seo as critical
    critical_types = [SubtaskType.CRAWL_DISCOVERY, SubtaskType.TECHNICAL_SEO]
    
    return db.query(ScanSubtask).filter(
        ScanSubtask.orchestration_id == orchestration_id,
        ScanSubtask.status == SubtaskStatus.FAILED,
        ScanSubtask.subtask_type.in_(critical_types)
    ).count()


def create_stage_log(
    db: Session,
    orchestration_id: uuid.UUID,
    to_stage: str,
    event_type: str,
    from_stage: Optional[str] = None,
    transition_reason: Optional[str] = None,
    event_data: Optional[Dict[str, Any]] = None,
    message: Optional[str] = None,
    subtask_id: Optional[uuid.UUID] = None,
    worker_id: Optional[str] = None,
    duration_ms: Optional[int] = None
) -> ScanStageLog:
    """Create a stage log entry."""
    log = ScanStageLog(
        orchestration_id=orchestration_id,
        from_stage=from_stage,
        to_stage=to_stage,
        transition_reason=transition_reason,
        event_type=event_type,
        event_data=event_data,
        message=message,
        subtask_id=subtask_id,
        worker_id=worker_id,
        duration_ms=duration_ms
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_orchestration_logs(
    db: Session,
    orchestration_id: uuid.UUID,
    limit: int = 100
) -> List[ScanStageLog]:
    """Get stage logs for an orchestration."""
    return db.query(ScanStageLog).filter(
        ScanStageLog.orchestration_id == orchestration_id
    ).order_by(desc(ScanStageLog.timestamp)).limit(limit).all()


def create_artifact(
    db: Session,
    orchestration_id: uuid.UUID,
    artifact_type: str,
    artifact_name: str,
    artifact_key: str,
    subtask_id: Optional[uuid.UUID] = None,
    file_path: Optional[str] = None,
    file_size_bytes: Optional[int] = None,
    mime_type: Optional[str] = None,
    storage_uri: Optional[str] = None,
    artifact_metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None
) -> ScanArtifact:
    """Create a scan artifact record."""
    artifact = ScanArtifact(
        orchestration_id=orchestration_id,
        subtask_id=subtask_id,
        artifact_type=artifact_type,
        artifact_name=artifact_name,
        artifact_key=artifact_key,
        file_path=file_path,
        file_size_bytes=file_size_bytes,
        mime_type=mime_type,
        storage_uri=storage_uri,
        artifact_metadata=artifact_metadata,
        tags=tags
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)
    return artifact


def get_orchestration_artifacts(
    db: Session,
    orchestration_id: uuid.UUID,
    artifact_type: Optional[str] = None
) -> List[ScanArtifact]:
    """Get artifacts for an orchestration."""
    query = db.query(ScanArtifact).filter(ScanArtifact.orchestration_id == orchestration_id)
    
    if artifact_type:
        query = query.filter(ScanArtifact.artifact_type == artifact_type)
    
    return query.order_by(ScanArtifact.created_at).all()


def get_user_orchestrations(
    db: Session,
    user_id: int,
    project_id: Optional[int] = None,
    scan_type: Optional[str] = None,
    current_stage: Optional[ScanStage] = None,
    limit: int = 50,
    offset: int = 0
) -> List[ScanOrchestration]:
    """Get orchestrations for a user with filtering."""
    query = db.query(ScanOrchestration).filter(ScanOrchestration.user_id == user_id)
    
    if project_id:
        query = query.filter(ScanOrchestration.project_id == project_id)
    
    if scan_type:
        query = query.filter(ScanOrchestration.scan_type == scan_type)
    
    if current_stage:
        query = query.filter(ScanOrchestration.current_stage == current_stage)
    
    return query.order_by(desc(ScanOrchestration.queued_at)).offset(offset).limit(limit).all()


def get_active_orchestrations(db: Session, limit: int = 100) -> List[ScanOrchestration]:
    """Get currently active orchestrations."""
    active_stages = [
        ScanStage.QUEUED,
        ScanStage.RESERVING_CREDITS,
        ScanStage.RUNNING_SUBTASKS,
        ScanStage.AGGREGATING,
        ScanStage.AI_ENRICHMENT,
        ScanStage.SCORING
    ]
    
    return db.query(ScanOrchestration).filter(
        ScanOrchestration.current_stage.in_(active_stages)
    ).order_by(ScanOrchestration.priority.desc(), ScanOrchestration.queued_at).limit(limit).all()


def create_dependency(
    db: Session,
    dependent_scan_id: uuid.UUID,
    prerequisite_scan_id: uuid.UUID,
    dependency_type: str,
    condition_config: Optional[Dict[str, Any]] = None
) -> ScanDependency:
    """Create a scan dependency."""
    dependency = ScanDependency(
        dependent_scan_id=dependent_scan_id,
        prerequisite_scan_id=prerequisite_scan_id,
        dependency_type=dependency_type,
        condition_config=condition_config
    )
    db.add(dependency)
    db.commit()
    db.refresh(dependency)
    return dependency


def check_dependencies_satisfied(db: Session, orchestration_id: uuid.UUID) -> bool:
    """Check if all dependencies for an orchestration are satisfied."""
    unsatisfied = db.query(ScanDependency).filter(
        ScanDependency.dependent_scan_id == orchestration_id,
        ScanDependency.is_satisfied == False
    ).count()
    
    return unsatisfied == 0




