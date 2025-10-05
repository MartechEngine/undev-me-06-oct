"""
Enhanced Scan Orchestration Models

7-stage scan orchestration state machine with subtask tracking,
artifact manifests, and comprehensive progress monitoring.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from enum import Enum

from app.db.base import Base


class ScanStage(str, Enum):
    """7-stage scan orchestration states."""
    QUEUED = "queued"
    RESERVING_CREDITS = "reserving_credits"
    RUNNING_SUBTASKS = "running_subtasks"
    AGGREGATING = "aggregating"
    AI_ENRICHMENT = "ai_enrichment"
    SCORING = "scoring"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class SubtaskType(str, Enum):
    """Types of subtasks in scan orchestration."""
    CRAWL_DISCOVERY = "crawl_discovery"
    PAGE_ANALYSIS = "page_analysis"
    TECHNICAL_SEO = "technical_seo"
    CONTENT_ANALYSIS = "content_analysis"
    PERFORMANCE_CHECK = "performance_check"
    ACCESSIBILITY_AUDIT = "accessibility_audit"
    SECURITY_SCAN = "security_scan"
    COMPETITOR_ANALYSIS = "competitor_analysis"
    KEYWORD_RESEARCH = "keyword_research"
    BACKLINK_ANALYSIS = "backlink_analysis"
    AI_CITATION_DISCOVERY = "ai_citation_discovery"
    AI_READINESS_AUDIT = "ai_readiness_audit"
    FAQ_SNIPPET_RECOMMENDATIONS = "faq_snippet_recommendations"


class SubtaskStatus(str, Enum):
    """Status of individual subtasks."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class ScanOrchestration(Base):
    """
    Enhanced scan orchestration with 7-stage state machine.
    """
    __tablename__ = "scan_orchestrations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Scan identification
    scan_id = Column(String(36), nullable=False, unique=True, index=True)
    scan_type = Column(String(50), nullable=False)
    target_url = Column(String(2000), nullable=False)
    
    # State machine
    current_stage = Column(String(30), default=ScanStage.QUEUED, index=True)
    previous_stage = Column(String(30), nullable=True)
    stage_history = Column(JSON, nullable=True)  # Array of stage transitions
    
    # Progress tracking
    total_subtasks = Column(Integer, default=0)
    completed_subtasks = Column(Integer, default=0)
    failed_subtasks = Column(Integer, default=0)
    progress_percentage = Column(Float, default=0.0)
    
    # Credit management
    estimated_credits = Column(Integer, nullable=True)
    reserved_credits = Column(Integer, nullable=True)
    consumed_credits = Column(Integer, default=0)
    reservation_key = Column(String(255), nullable=True)
    
    # Configuration and context
    scan_config = Column(JSON, nullable=True)  # Scan parameters and settings
    priority = Column(Integer, default=5)  # 1-10 priority scale
    
    # Timing and performance
    queued_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    estimated_duration_minutes = Column(Integer, nullable=True)
    actual_duration_minutes = Column(Integer, nullable=True)
    
    # Results and artifacts
    scan_results = Column(JSON, nullable=True)  # Final aggregated results
    artifact_manifest = Column(JSON, nullable=True)  # Manifest of all generated artifacts
    error_details = Column(JSON, nullable=True)  # Error information if failed
    
    # Metadata
    worker_id = Column(String(100), nullable=True)  # ID of worker processing scan
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Relationships
    user = relationship("User")
    project = relationship("Project")
    subtasks = relationship("ScanSubtask", back_populates="orchestration", cascade="all, delete-orphan")
    stage_logs = relationship("ScanStageLog", back_populates="orchestration", cascade="all, delete-orphan")


class ScanSubtask(Base):
    """
    Individual subtasks within a scan orchestration.
    """
    __tablename__ = "scan_subtasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    orchestration_id = Column(UUID(as_uuid=True), ForeignKey("scan_orchestrations.id"), nullable=False, index=True)
    
    # Subtask identification
    subtask_type = Column(String(50), nullable=False)
    subtask_name = Column(String(255), nullable=False)
    subtask_key = Column(String(100), nullable=False)  # Unique key within orchestration
    
    # Status and progress
    status = Column(String(20), default=SubtaskStatus.PENDING, index=True)
    progress_percentage = Column(Float, default=0.0)
    
    # Dependencies and ordering
    depends_on = Column(JSON, nullable=True)  # Array of subtask keys this depends on
    execution_order = Column(Integer, default=0)
    can_run_parallel = Column(Boolean, default=True)
    
    # Configuration
    subtask_config = Column(JSON, nullable=True)  # Subtask-specific configuration
    timeout_minutes = Column(Integer, default=30)
    
    # Execution tracking
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=2)
    
    # Results and artifacts
    subtask_results = Column(JSON, nullable=True)  # Subtask output data
    artifacts_generated = Column(JSON, nullable=True)  # List of generated artifacts
    error_details = Column(JSON, nullable=True)  # Error information if failed
    
    # Resource usage
    credits_consumed = Column(Integer, default=0)
    api_calls_made = Column(Integer, default=0)
    data_processed_mb = Column(Float, nullable=True)
    
    # Worker information
    worker_id = Column(String(100), nullable=True)
    worker_node = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    orchestration = relationship("ScanOrchestration", back_populates="subtasks")


class ScanStageLog(Base):
    """
    Log of stage transitions and events in scan orchestration.
    """
    __tablename__ = "scan_stage_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    orchestration_id = Column(UUID(as_uuid=True), ForeignKey("scan_orchestrations.id"), nullable=False, index=True)
    
    # Stage transition details
    from_stage = Column(String(30), nullable=True)
    to_stage = Column(String(30), nullable=False)
    transition_reason = Column(String(255), nullable=True)
    
    # Event details
    event_type = Column(String(50), nullable=False)  # stage_change, error, retry, etc.
    event_data = Column(JSON, nullable=True)  # Additional event information
    message = Column(Text, nullable=True)
    
    # Context
    subtask_id = Column(UUID(as_uuid=True), nullable=True)  # Related subtask if applicable
    worker_id = Column(String(100), nullable=True)
    
    # Timing
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    duration_ms = Column(Integer, nullable=True)  # Duration of stage/event
    
    # Relationships
    orchestration = relationship("ScanOrchestration", back_populates="stage_logs")


class ScanArtifact(Base):
    """
    Artifacts generated during scan orchestration (screenshots, reports, data files).
    """
    __tablename__ = "scan_artifacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    orchestration_id = Column(UUID(as_uuid=True), ForeignKey("scan_orchestrations.id"), nullable=False, index=True)
    subtask_id = Column(UUID(as_uuid=True), ForeignKey("scan_subtasks.id"), nullable=True, index=True)
    
    # Artifact identification
    artifact_type = Column(String(50), nullable=False)  # screenshot, report, data_export, etc.
    artifact_name = Column(String(255), nullable=False)
    artifact_key = Column(String(100), nullable=False)  # Unique key within orchestration
    
    # File information
    file_path = Column(String(1000), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    mime_type = Column(String(100), nullable=True)
    file_hash = Column(String(64), nullable=True)  # SHA-256 hash
    
    # Storage information
    storage_provider = Column(String(50), nullable=True)  # local, s3, gcs, etc.
    storage_uri = Column(String(1000), nullable=True)
    is_public = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Metadata
    artifact_metadata = Column(JSON, nullable=True)  # Type-specific metadata
    tags = Column(JSON, nullable=True)  # Array of tags for categorization
    
    # Access tracking
    download_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    orchestration = relationship("ScanOrchestration")
    subtask = relationship("ScanSubtask")


class ScanDependency(Base):
    """
    Dependencies between scan orchestrations for complex workflows.
    """
    __tablename__ = "scan_dependencies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Dependency relationship
    dependent_scan_id = Column(UUID(as_uuid=True), ForeignKey("scan_orchestrations.id"), nullable=False, index=True)
    prerequisite_scan_id = Column(UUID(as_uuid=True), ForeignKey("scan_orchestrations.id"), nullable=False, index=True)
    
    # Dependency configuration
    dependency_type = Column(String(50), nullable=False)  # sequential, parallel, conditional
    condition_config = Column(JSON, nullable=True)  # Conditions for conditional dependencies
    
    # Status tracking
    is_satisfied = Column(Boolean, default=False)
    satisfied_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    dependent_scan = relationship("ScanOrchestration", foreign_keys=[dependent_scan_id])
    prerequisite_scan = relationship("ScanOrchestration", foreign_keys=[prerequisite_scan_id])





