"""
Competitive Features schemas for API request/response validation.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ContentGap(BaseModel):
    """Content gap opportunity."""
    keyword: str = Field(..., description="Target keyword")
    gap_type: str = Field(..., description="Type of gap (missing_content, weak_content, etc.)")
    opportunity_score: int = Field(..., ge=0, le=100, description="Opportunity score (0-100)")
    competitor_coverage: List[str] = Field(..., description="Competitors covering this keyword")
    recommended_action: str = Field(..., description="Recommended action to address gap")
    estimated_traffic_potential: int = Field(..., description="Estimated monthly traffic potential")


class CompetitorStrength(BaseModel):
    """Competitor strength analysis."""
    domain: str = Field(..., description="Competitor domain")
    strength_area: str = Field(..., description="Area of strength")
    content_count: int = Field(..., description="Number of relevant content pieces")
    avg_performance_score: float = Field(..., description="Average performance score")


class ContentRecommendation(BaseModel):
    """Content strategy recommendation."""
    priority: str = Field(..., description="Priority level (low, medium, high)")
    title: str = Field(..., description="Recommendation title")
    description: str = Field(..., description="Detailed description")
    estimated_effort: str = Field(..., description="Estimated effort required")
    potential_impact: str = Field(..., description="Potential impact description")


class ContentGapAnalysisResponse(BaseModel):
    """Response schema for content gap analysis."""
    project_id: int = Field(..., description="Project ID")
    analysis_date: str = Field(..., description="Analysis timestamp")
    content_gaps: List[ContentGap] = Field(..., description="Identified content gaps")
    competitor_strengths: List[CompetitorStrength] = Field(..., description="Competitor strength analysis")
    recommendations: List[ContentRecommendation] = Field(..., description="Strategic recommendations")


class SERPFeature(BaseModel):
    """SERP feature analysis for a keyword."""
    keyword: str = Field(..., description="Target keyword")
    features_present: List[str] = Field(..., description="SERP features present")
    your_presence: Dict[str, bool] = Field(..., description="Your presence in each feature")
    opportunity_score: int = Field(..., ge=0, le=100, description="Opportunity score")
    recommendations: List[str] = Field(..., description="Optimization recommendations")


class FeatureOpportunity(BaseModel):
    """SERP feature opportunity summary."""
    feature_type: str = Field(..., description="Type of SERP feature")
    opportunity_count: int = Field(..., description="Number of opportunities")
    avg_opportunity_score: float = Field(..., description="Average opportunity score")
    top_keywords: List[str] = Field(..., description="Top opportunity keywords")


class SERPFeaturesResponse(BaseModel):
    """Response schema for SERP features analysis."""
    project_id: int = Field(..., description="Project ID")
    analysis_date: str = Field(..., description="Analysis timestamp")
    serp_features: List[SERPFeature] = Field(..., description="SERP feature analysis by keyword")
    feature_opportunities: List[FeatureOpportunity] = Field(..., description="Feature opportunity summary")
    competitive_landscape: Dict[str, Any] = Field(..., description="Competitive landscape overview")


class PerformanceMetric(BaseModel):
    """Performance metric with trend."""
    current: float = Field(..., description="Current value")
    change: float = Field(..., description="Change from previous period")
    trend: str = Field(..., description="Trend direction (up, down, stable)")


class PerformanceInsight(BaseModel):
    """Performance insight."""
    type: str = Field(..., description="Insight type")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Insight description")
    impact: str = Field(..., description="Impact type (positive, negative, neutral)")
    priority: str = Field(..., description="Priority level")


class PerformanceRecommendation(BaseModel):
    """Performance improvement recommendation."""
    category: str = Field(..., description="Recommendation category")
    title: str = Field(..., description="Recommendation title")
    description: str = Field(..., description="Detailed description")
    estimated_impact: str = Field(..., description="Estimated impact")
    effort_level: str = Field(..., description="Required effort level")


class PerformanceHubResponse(BaseModel):
    """Response schema for performance hub."""
    project_id: int = Field(..., description="Project ID")
    time_period: str = Field(..., description="Analysis time period")
    analysis_date: str = Field(..., description="Analysis timestamp")
    performance_metrics: Dict[str, PerformanceMetric] = Field(..., description="Key performance metrics")
    competitive_benchmarks: Dict[str, Dict[str, float]] = Field(..., description="Competitive benchmarks")
    insights: List[PerformanceInsight] = Field(..., description="Performance insights")
    recommendations: List[PerformanceRecommendation] = Field(..., description="Improvement recommendations")


class CompetitorContent(BaseModel):
    """Competitor content analysis."""
    url: str = Field(..., description="Content URL")
    title: str = Field(..., description="Content title")
    content_type: str = Field(..., description="Content type")
    word_count: int = Field(..., description="Word count")
    estimated_traffic: int = Field(..., description="Estimated monthly traffic")
    ranking_keywords: int = Field(..., description="Number of ranking keywords")
    top_keywords: List[str] = Field(..., description="Top ranking keywords")
    content_score: int = Field(..., ge=0, le=100, description="Content quality score")
    last_updated: str = Field(..., description="Last updated date")


class ContentTheme(BaseModel):
    """Content theme analysis."""
    theme: str = Field(..., description="Content theme")
    content_count: int = Field(..., description="Number of content pieces")
    avg_performance: float = Field(..., description="Average performance score")
    opportunity_score: int = Field(..., ge=0, le=100, description="Opportunity score")


class GapOpportunity(BaseModel):
    """Content gap opportunity."""
    content_gap: str = Field(..., description="Content gap description")
    competitor_coverage: bool = Field(..., description="Whether competitor covers this")
    your_coverage: bool = Field(..., description="Whether you cover this")
    opportunity_score: int = Field(..., ge=0, le=100, description="Opportunity score")
    estimated_traffic_potential: int = Field(..., description="Traffic potential")


class ContentInsight(BaseModel):
    """Content strategy insight."""
    type: str = Field(..., description="Insight type")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Insight description")
    actionable_insight: str = Field(..., description="Actionable recommendation")


class CompetitorContentResponse(BaseModel):
    """Response schema for competitor content analysis."""
    project_id: int = Field(..., description="Project ID")
    competitor_domain: str = Field(..., description="Analyzed competitor domain")
    analysis_date: str = Field(..., description="Analysis timestamp")
    content_analysis: List[CompetitorContent] = Field(..., description="Content analysis results")
    content_themes: List[ContentTheme] = Field(..., description="Content theme analysis")
    gap_opportunities: List[GapOpportunity] = Field(..., description="Content gap opportunities")
    insights: List[ContentInsight] = Field(..., description="Strategic insights")


class KeyInsight(BaseModel):
    """Key competitive insight."""
    category: str = Field(..., description="Insight category")
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Detailed description")
    impact_score: int = Field(..., ge=0, le=100, description="Impact score")
    recommended_action: str = Field(..., description="Recommended action")
    estimated_timeline: str = Field(..., description="Estimated timeline")


class CompetitivePosition(BaseModel):
    """Overall competitive position."""
    overall_score: int = Field(..., ge=0, le=100, description="Overall competitive score")
    content_coverage: int = Field(..., ge=0, le=100, description="Content coverage score")
    technical_performance: int = Field(..., ge=0, le=100, description="Technical performance score")
    serp_visibility: int = Field(..., ge=0, le=100, description="SERP visibility score")
    trend: str = Field(..., description="Overall trend direction")


class PriorityAction(BaseModel):
    """Priority action item."""
    priority: int = Field(..., description="Priority ranking")
    action: str = Field(..., description="Action description")
    reason: str = Field(..., description="Reason for priority")
    estimated_impact: str = Field(..., description="Estimated impact")
    effort_required: str = Field(..., description="Effort level required")


class MarketTrend(BaseModel):
    """Market trend insight."""
    trend: str = Field(..., description="Trend description")
    impact: str = Field(..., description="Impact on strategy")
    confidence: int = Field(..., ge=0, le=100, description="Confidence level")
    time_sensitivity: str = Field(..., description="Time sensitivity level")


class CompetitiveInsightsResponse(BaseModel):
    """Response schema for comprehensive competitive insights."""
    project_id: int = Field(..., description="Project ID")
    analysis_date: str = Field(..., description="Analysis timestamp")
    time_period: str = Field(..., description="Analysis time period")
    key_insights: List[KeyInsight] = Field(..., description="Key competitive insights")
    competitive_position: CompetitivePosition = Field(..., description="Overall competitive position")
    priority_actions: List[PriorityAction] = Field(..., description="Priority action items")
    market_trends: List[MarketTrend] = Field(..., description="Relevant market trends")




