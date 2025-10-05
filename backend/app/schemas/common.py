"""
Common schemas for API responses and error handling
"""
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field
from datetime import datetime


class ErrorDetail(BaseModel):
    """Standard error detail structure."""
    code: str = Field(..., description="Error code for programmatic handling")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field name if validation error")


class ErrorResponse(BaseModel):
    """Standard error response envelope."""
    success: bool = Field(False, description="Always false for error responses")
    error: ErrorDetail = Field(..., description="Error details")
    request_id: Optional[str] = Field(None, description="Request ID for tracing")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")


class SuccessResponse(BaseModel):
    """Standard success response envelope."""
    success: bool = Field(True, description="Always true for success responses")
    data: Any = Field(..., description="Response payload")
    message: Optional[str] = Field(None, description="Optional success message")
    request_id: Optional[str] = Field(None, description="Request ID for tracing")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class PaginationMeta(BaseModel):
    """Pagination metadata."""
    page: int = Field(..., description="Current page number (1-based)")
    per_page: int = Field(..., description="Items per page")
    total_items: int = Field(..., description="Total number of items")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")


class PaginatedResponse(BaseModel):
    """Paginated response envelope."""
    success: bool = Field(True, description="Always true for success responses")
    data: List[Any] = Field(..., description="List of items for current page")
    meta: PaginationMeta = Field(..., description="Pagination metadata")
    request_id: Optional[str] = Field(None, description="Request ID for tracing")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status: healthy, degraded, unhealthy")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Health check timestamp")
    checks: Dict[str, Any] = Field(default_factory=dict, description="Individual component health checks")


class AsyncTaskResponse(BaseModel):
    """Response for async task initiation."""
    success: bool = Field(True, description="Task initiation success")
    task_id: str = Field(..., description="Unique task identifier")
    status: str = Field(..., description="Initial task status")
    estimated_duration: Optional[int] = Field(None, description="Estimated duration in seconds")
    progress_url: Optional[str] = Field(None, description="URL to check task progress")
    sse_channel: Optional[str] = Field(None, description="SSE channel for real-time updates")


class TaskStatusResponse(BaseModel):
    """Response for task status check."""
    task_id: str = Field(..., description="Task identifier")
    status: str = Field(..., description="Current task status")
    progress_percentage: Optional[int] = Field(None, description="Progress percentage (0-100)")
    message: Optional[str] = Field(None, description="Current status message")
    result: Optional[Any] = Field(None, description="Task result if completed")
    error: Optional[ErrorDetail] = Field(None, description="Error details if failed")
    created_at: datetime = Field(..., description="Task creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
