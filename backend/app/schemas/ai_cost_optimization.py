"""
AI Cost Optimization schemas for API request/response validation.
"""

from datetime import date
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class DailyUsageStats(BaseModel):
    """Daily AI usage statistics."""
    date: str = Field(..., description="Date in ISO format")
    calls: int = Field(..., description="Number of AI API calls")
    tokens: int = Field(..., description="Total tokens used")
    cost_estimate: float = Field(..., description="Estimated cost in USD")


class ProviderUsageStats(BaseModel):
    """Usage statistics by AI provider."""
    calls: int = Field(..., description="Number of API calls")
    tokens: int = Field(..., description="Total tokens used")
    cost_estimate: float = Field(..., description="Estimated cost in USD")


class CreditUsageStats(BaseModel):
    """Credit usage statistics."""
    total_credits_used: int = Field(..., description="Total credits consumed")
    transactions: int = Field(..., description="Number of credit transactions")
    average_per_day: float = Field(..., description="Average credits used per day")


class OptimizationRecommendation(BaseModel):
    """AI cost optimization recommendation."""
    type: str = Field(..., description="Recommendation type")
    priority: str = Field(..., description="Priority level (low, medium, high)")
    title: str = Field(..., description="Recommendation title")
    description: str = Field(..., description="Detailed description")
    actions: List[str] = Field(..., description="Suggested actions")


class AICostStatsResponse(BaseModel):
    """Response schema for AI usage statistics."""
    period_days: int = Field(..., description="Analysis period in days")
    total_ai_calls: int = Field(..., description="Total AI API calls")
    total_tokens: int = Field(..., description="Total tokens used")
    total_cost_estimate: float = Field(..., description="Total estimated cost in USD")
    usage_by_provider: Dict[str, ProviderUsageStats] = Field(..., description="Usage stats by provider")
    daily_usage: List[DailyUsageStats] = Field(..., description="Daily usage breakdown")
    credit_usage: CreditUsageStats = Field(..., description="Credit usage statistics")
    optimization_recommendations: List[OptimizationRecommendation] = Field(..., description="Cost optimization recommendations")


class CostAlert(BaseModel):
    """Cost threshold alert."""
    type: str = Field(..., description="Alert type")
    message: str = Field(..., description="Alert message")
    severity: str = Field(..., description="Alert severity (warning, critical)")


class CostThresholds(BaseModel):
    """Cost monitoring thresholds."""
    daily_warning: float = Field(..., description="Daily warning threshold in USD")
    daily_critical: float = Field(..., description="Daily critical threshold in USD")
    monthly_warning: float = Field(..., description="Monthly warning threshold in USD")
    monthly_critical: float = Field(..., description="Monthly critical threshold in USD")


class CurrentCostStats(BaseModel):
    """Current cost statistics."""
    daily_average: float = Field(..., description="Daily average cost in USD")
    monthly_projection: float = Field(..., description="Monthly projected cost in USD")
    monthly_actual: float = Field(..., description="Monthly actual cost in USD")


class CostThresholdResponse(BaseModel):
    """Response schema for cost threshold monitoring."""
    thresholds: CostThresholds = Field(..., description="Configured thresholds")
    current_stats: CurrentCostStats = Field(..., description="Current cost statistics")
    alerts: List[CostAlert] = Field(..., description="Active cost alerts")
    status: str = Field(..., description="Overall status (normal, warning, critical)")


class OptimizationRecommendationsResponse(BaseModel):
    """Response schema for optimization recommendations."""
    recommendations: List[OptimizationRecommendation] = Field(..., description="List of optimization recommendations")




