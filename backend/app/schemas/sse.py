from enum import Enum
from typing import Optional, Any, Dict
from pydantic import BaseModel, Field


class SSEEventType(str, Enum):
    # Scan Events
    SCAN_STARTED = "SCAN_STARTED"
    SCAN_COMPLETED = "SCAN_COMPLETED"
    SCAN_FAILED = "SCAN_FAILED"
    SCAN_CANCELED = "SCAN_CANCELED"
    STAGE_CHANGED = "STAGE_CHANGED"
    SUBTASK_STARTED = "SUBTASK_STARTED"
    SUBTASK_COMPLETED = "SUBTASK_COMPLETED"
    SUBTASK_FAILED = "SUBTASK_FAILED"

    # Progress Events
    PROGRESS_UPDATE = "PROGRESS_UPDATE"
    BATCH_PROGRESS = "BATCH_PROGRESS"

    # Cache Events
    CACHE_HIT = "CACHE_HIT"
    CACHE_MISS = "CACHE_MISS"
    CACHE_INVALIDATED = "CACHE_INVALIDATED"

    # Budget and Credit Events
    BUDGET_UPDATED = "BUDGET_UPDATED"
    CREDIT_CONSUMED = "CREDIT_CONSUMED"
    CREDIT_RESERVED = "CREDIT_RESERVED"
    CREDIT_REFUNDED = "CREDIT_REFUNDED"
    BUDGET_WARNING = "BUDGET_WARNING"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"

    # Content / AI Events
    CONTENT_GENERATED = "CONTENT_GENERATED"
    CONTENT_ANALYZED = "CONTENT_ANALYZED"
    ASSET_UPLOADED = "ASSET_UPLOADED"
    ASSET_PROCESSED = "ASSET_PROCESSED"
    AI_RESPONSE_READY = "AI_RESPONSE_READY"
    AI_PROCESSING = "AI_PROCESSING"
    AI_ERROR = "AI_ERROR"

    # System / Connection Events
    HEARTBEAT = "HEARTBEAT"
    CONNECTION_ESTABLISHED = "CONNECTION_ESTABLISHED"
    RECONNECTION_SUCCESS = "RECONNECTION_SUCCESS"
    ERROR = "ERROR"
    WARNING = "WARNING"


class SSEEventEnvelope(BaseModel):
    event_id: str = Field(..., description="Server-generated event ID")
    correlation_id: str = Field(..., description="Correlation ID for tracing across services")
    event_type: SSEEventType
    project_id: Optional[int] = Field(None, description="Owning project for the event")
    timestamp: str = Field(..., description="ISO-8601 UTC timestamp")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event payload (redacted as needed)")


class BudgetUpdatedPayload(BaseModel):
    project_id: int
    available_credits: int
    reserved_credits: int
    delta: int


class ProgressUpdatePayload(BaseModel):
    scan_id: str
    stage: Optional[str] = None
    progress_percentage: Optional[int] = None
    message: Optional[str] = None


class CacheEventPayload(BaseModel):
    provider: str
    endpoint: str
    params_hash: str
    ttl_seconds_remaining: Optional[int] = None




