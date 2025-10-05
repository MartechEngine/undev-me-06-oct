from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

from pydantic import BaseModel, Field


class FreshnessState(str, Enum):
    """Data freshness states for DCS results."""
    FRESH = "fresh"  # Data pulled < TTL; no fallbacks
    STALE = "stale"  # Latest cache used; age within policy
    DEGRADED = "degraded"  # Fallback heuristics used due to third-party failure
    UNAVAILABLE = "unavailable"  # Neither cache nor fallback available


class IssueSeverity(str, Enum):
    """Issue severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class PillarScore(BaseModel):
    """Individual pillar score breakdown."""
    name: str = Field(..., description="Pillar name (Technical, Content, Authority, Experience, Schema)")
    score: float = Field(..., ge=0, le=100, description="Pillar score (0-100)")
    weight: float = Field(..., ge=0, le=1, description="Pillar weight in overall DCS")
    trend: Optional[str] = Field(None, description="Trend vs previous scan (up/down/stable)")
    issues_count: int = Field(0, ge=0, description="Number of issues in this pillar")
    top_issues: List[str] = Field(default_factory=list, description="Top 3 issue names")


class DCSScore(BaseModel):
    """DCS score with breakdown."""
    overall_score: float = Field(..., ge=0, le=100, description="Overall DCS score")
    trend: Optional[str] = Field(None, description="Trend vs previous scan")
    pillars: List[PillarScore] = Field(..., description="Per-pillar breakdown")
    catalog_version: str = Field(..., description="Scoring catalog version used")
    catalog_checksum: str = Field(..., description="Checksum for reproducibility")


class FreshnessMap(BaseModel):
    """Data freshness summary."""
    fresh_percent: float = Field(..., ge=0, le=100, description="Percentage of fresh data")
    stale_percent: float = Field(..., ge=0, le=100, description="Percentage of stale data")
    degraded_percent: float = Field(..., ge=0, le=100, description="Percentage of degraded data")
    unavailable_percent: float = Field(..., ge=0, le=100, description="Percentage of unavailable data")


class CostSummary(BaseModel):
    """Cost summary for scan."""
    credits_spent: int = Field(..., ge=0, description="Credits spent on this scan")
    credits_saved: int = Field(..., ge=0, description="Credits saved via cache hits")
    api_calls_made: int = Field(..., ge=0, description="Number of external API calls")
    cache_hits: int = Field(..., ge=0, description="Number of cache hits")


class ScanSummaryResponse(BaseModel):
    """Scan summary with DCS scores, counts, freshness, and costs."""
    scan_id: str = Field(..., description="Scan identifier")
    project_id: int = Field(..., description="Project ID")
    scan_type: str = Field(..., description="Type of scan (quick/deep)")
    status: str = Field(..., description="Scan status")
    created_at: datetime = Field(..., description="Scan creation timestamp")
    completed_at: Optional[datetime] = Field(None, description="Scan completion timestamp")
    
    dcs_scores: DCSScore = Field(..., description="DCS score breakdown")
    freshness_map: FreshnessMap = Field(..., description="Data freshness summary")
    cost_summary: CostSummary = Field(..., description="Cost and usage summary")
    
    total_issues: int = Field(..., ge=0, description="Total number of issues found")
    critical_issues: int = Field(..., ge=0, description="Number of critical issues")
    pages_analyzed: int = Field(..., ge=0, description="Number of pages analyzed")


class IssueMetric(BaseModel):
    """Key metric for an issue."""
    name: str = Field(..., description="Metric name")
    value: Any = Field(..., description="Metric value")
    unit: Optional[str] = Field(None, description="Metric unit")
    threshold: Optional[float] = Field(None, description="Threshold for this metric")


class AffectedPage(BaseModel):
    """Page affected by an issue."""
    url: str = Field(..., description="Page URL")
    title: Optional[str] = Field(None, description="Page title")
    metric_value: Optional[Any] = Field(None, description="Metric value for this page")
    screenshot_url: Optional[str] = Field(None, description="Screenshot URL if available")


class Issue(BaseModel):
    """Individual DCS issue."""
    id: str = Field(..., description="Issue identifier")
    name: str = Field(..., description="Issue name")
    pillar: str = Field(..., description="Pillar this issue belongs to")
    severity: IssueSeverity = Field(..., description="Issue severity")
    freshness_state: FreshnessState = Field(..., description="Data freshness state")
    
    affected_pages_count: int = Field(..., ge=0, description="Number of affected pages")
    key_metrics: List[IssueMetric] = Field(default_factory=list, description="Key metrics for this issue")
    
    description: str = Field(..., description="Issue description")
    why_it_matters: str = Field(..., description="Why this issue matters for SEO")
    how_calculated: str = Field(..., description="How the issue was calculated")
    
    example_pages: List[AffectedPage] = Field(default_factory=list, description="Example affected pages")
    
    # Action suggestions
    suggested_actions: List[str] = Field(default_factory=list, description="Suggested fix actions")
    estimated_impact: Optional[str] = Field(None, description="Estimated impact of fixing")
    effort_level: Optional[str] = Field(None, description="Effort level (low/medium/high)")


class IssueListResponse(BaseModel):
    """Paginated list of issues with filters."""
    scan_id: str = Field(..., description="Scan identifier")
    total_count: int = Field(..., ge=0, description="Total number of issues")
    page: int = Field(..., ge=1, description="Current page number")
    page_size: int = Field(..., ge=1, description="Items per page")
    
    issues: List[Issue] = Field(..., description="List of issues for current page")
    
    # Filter summary
    applied_filters: Dict[str, Any] = Field(default_factory=dict, description="Applied filters")


class IssueDetailResponse(BaseModel):
    """Detailed issue information."""
    issue: Issue = Field(..., description="Issue details")
    all_affected_pages: List[AffectedPage] = Field(..., description="All pages affected by this issue")
    
    # Historical data if available
    trend_data: Optional[Dict[str, Any]] = Field(None, description="Historical trend data")
    
    # Related issues
    related_issues: List[str] = Field(default_factory=list, description="Related issue IDs")


class ActionStep(BaseModel):
    """Individual action step."""
    id: str = Field(..., description="Step identifier")
    title: str = Field(..., description="Step title")
    description: str = Field(..., description="Step description")
    type: str = Field(..., description="Step type (manual/automated/approval)")
    estimated_time: Optional[str] = Field(None, description="Estimated time to complete")
    risk_level: str = Field(..., description="Risk level (low/medium/high)")
    
    # For automated steps
    automation_available: bool = Field(False, description="Whether step can be automated")
    requires_approval: bool = Field(False, description="Whether step requires approval")


class ActionPlanResponse(BaseModel):
    """Generated action plan for fixing issues."""
    plan_id: str = Field(..., description="Plan identifier")
    issue_ids: List[str] = Field(..., description="Issues this plan addresses")
    
    title: str = Field(..., description="Plan title")
    description: str = Field(..., description="Plan description")
    
    steps: List[ActionStep] = Field(..., description="Ordered list of action steps")
    
    # Cost and impact estimates
    estimated_cost: Optional[int] = Field(None, description="Estimated cost in credits")
    estimated_impact: Optional[str] = Field(None, description="Estimated DCS score improvement")
    estimated_duration: Optional[str] = Field(None, description="Estimated completion time")
    
    # Safety and approval requirements
    requires_approval: bool = Field(False, description="Whether plan requires approval")
    safety_checks: List[str] = Field(default_factory=list, description="Safety checks to perform")
    
    created_at: datetime = Field(..., description="Plan creation timestamp")




