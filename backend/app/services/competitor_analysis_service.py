from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import json
import asyncio
import random
import math
from uuid import uuid4

from app.models.project_competitor import (
    ProjectCompetitor, 
    CompetitorThreatLevel, 
    CompetitorAnalysisStatus, 
    AIReadinessLevel
)
from app.schemas.competitor import (
    CompetitorAnalysisResult,
    CompetitorVisualMap,
    AIReadinessReport,
    CompetitorDashboard,
    CompetitorMetrics,
    CompetitorComparison,
    CompetitorMapPosition,
    BulkCompetitorResponse,
    CompetitorExportResponse
)
from app.core.logging import get_logger
logger = get_logger(__name__)
from app.core.sse_manager import SSEManager


class CompetitorAnalysisService:
    def __init__(self, db: Session, sse_manager: Optional[SSEManager] = None):
        self.db = db
        self.sse_manager = sse_manager or SSEManager()
    
    async def analyze_competitor(self, competitor_id: int, analysis_config: Dict[str, Any]) -> CompetitorAnalysisResult:
        """Perform comprehensive competitor analysis with AI readiness assessment."""
        
        competitor = self.db.query(ProjectCompetitor).filter(ProjectCompetitor.id == competitor_id).first()
        if not competitor:
            raise ValueError(f"Competitor {competitor_id} not found")
        
        logger.info(f"Starting competitor analysis for {competitor.domain}")
        
        # Update status to analyzing
        competitor.analysis_status = CompetitorAnalysisStatus.analyzing
        competitor.last_analyzed = datetime.utcnow()
        self.db.commit()
        
        # Emit SSE event
        await self._emit_analysis_event(competitor.project_id, "COMPETITOR_ANALYSIS_STARTED", {
            "competitor_id": competitor_id,
            "domain": competitor.domain
        })
        
        try:
            start_time = datetime.utcnow()
            
            # 1. Gather basic company information
            await self._gather_company_info(competitor)
            await self._emit_progress_event(competitor.project_id, competitor_id, 20, "Gathering company information")
            
            # 2. Analyze digital presence
            if analysis_config.get("include_digital_metrics", True):
                await self._analyze_digital_presence(competitor)
                await self._emit_progress_event(competitor.project_id, competitor_id, 40, "Analyzing digital presence")
            
            # 3. AI readiness assessment
            if analysis_config.get("include_ai_readiness", True):
                await self._assess_ai_readiness(competitor)
                await self._emit_progress_event(competitor.project_id, competitor_id, 60, "Assessing AI readiness")
            
            # 4. Competitive intelligence
            if analysis_config.get("include_competitive_intelligence", True):
                await self._gather_competitive_intelligence(competitor)
                await self._emit_progress_event(competitor.project_id, competitor_id, 80, "Gathering competitive intelligence")
            
            # 5. Calculate threat score and positioning
            await self._calculate_threat_score(competitor)
            await self._calculate_map_position(competitor)
            await self._emit_progress_event(competitor.project_id, competitor_id, 100, "Finalizing analysis")
            
            # Update completion status
            end_time = datetime.utcnow()
            competitor.analysis_status = CompetitorAnalysisStatus.completed
            competitor.analysis_duration_seconds = int((end_time - start_time).total_seconds())
            competitor.analysis_confidence = random.uniform(0.75, 0.95)  # Simulated confidence
            competitor.data_freshness_days = 0
            competitor.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(competitor)
            
            # Emit completion event
            await self._emit_analysis_event(competitor.project_id, "COMPETITOR_ANALYSIS_COMPLETED", {
                "competitor_id": competitor_id,
                "domain": competitor.domain,
                "threat_level": competitor.threat_level,
                "ai_readiness_level": competitor.ai_readiness_level
            })
            
            return self._competitor_to_analysis_result(competitor)
            
        except Exception as e:
            logger.error(f"Error analyzing competitor {competitor.domain}: {str(e)}")
            competitor.analysis_status = CompetitorAnalysisStatus.failed
            competitor.error_message = str(e)
            self.db.commit()
            
            await self._emit_analysis_event(competitor.project_id, "COMPETITOR_ANALYSIS_FAILED", {
                "competitor_id": competitor_id,
                "domain": competitor.domain,
                "error": str(e)
            })
            
            raise
    
    async def _gather_company_info(self, competitor: ProjectCompetitor):
        """Gather basic company information (simulated)."""
        # In a real implementation, this would call external APIs
        await asyncio.sleep(0.5)  # Simulate API call
        
        competitor.company_name = competitor.company_name or f"Company {competitor.domain.split('.')[0].title()}"
        competitor.founded_year = random.randint(2000, 2023)
        competitor.employee_count_range = random.choice(["1-10", "11-50", "51-200", "201-1000", "1000+"])
        competitor.headquarters_location = random.choice(["San Francisco, CA", "New York, NY", "London, UK", "Berlin, Germany"])
        competitor.revenue_estimate = random.choice(["$1M-$5M", "$5M-$25M", "$25M-$100M", "$100M+"])
        competitor.funding_raised = random.choice(["Bootstrapped", "$1M", "$5M", "$25M", "$100M+"])
    
    async def _analyze_digital_presence(self, competitor: ProjectCompetitor):
        """Analyze digital presence and SEO metrics (simulated)."""
        await asyncio.sleep(0.7)  # Simulate analysis
        
        competitor.website_traffic_estimate = random.randint(1000, 1000000)
        competitor.domain_authority = random.randint(20, 95)
        competitor.seo_strength_score = random.uniform(30, 95)
        competitor.content_frequency = random.choice(["daily", "weekly", "monthly"])
        
        # Social media followers
        competitor.social_media_followers = {
            "linkedin": random.randint(100, 50000),
            "twitter": random.randint(50, 25000),
            "facebook": random.randint(200, 100000)
        }
    
    async def _assess_ai_readiness(self, competitor: ProjectCompetitor):
        """Assess AI readiness and digital maturity (simulated)."""
        await asyncio.sleep(0.8)  # Simulate AI analysis
        
        # AI tools detection (simulated)
        ai_tools = ["ChatGPT", "Google Analytics", "HubSpot", "Salesforce", "Mailchimp", "Zapier", "Intercom"]
        detected_tools = random.sample(ai_tools, random.randint(2, 5))
        competitor.ai_tools_detected = detected_tools
        
        # Scores
        competitor.automation_score = random.uniform(0.3, 0.9)
        competitor.digital_maturity_score = random.uniform(0.4, 0.95)
        
        # Determine AI readiness level
        avg_score = (competitor.automation_score + competitor.digital_maturity_score) / 2
        if avg_score >= 0.8:
            competitor.ai_readiness_level = AIReadinessLevel.expert
        elif avg_score >= 0.6:
            competitor.ai_readiness_level = AIReadinessLevel.advanced
        elif avg_score >= 0.4:
            competitor.ai_readiness_level = AIReadinessLevel.intermediate
        else:
            competitor.ai_readiness_level = AIReadinessLevel.basic
    
    async def _gather_competitive_intelligence(self, competitor: ProjectCompetitor):
        """Gather competitive intelligence (simulated)."""
        await asyncio.sleep(0.6)  # Simulate intelligence gathering
        
        competitor.strengths = [
            "Strong brand recognition",
            "Innovative product features",
            "Excellent customer service",
            "Competitive pricing"
        ][:random.randint(2, 4)]
        
        competitor.weaknesses = [
            "Limited market presence",
            "Outdated technology stack",
            "Poor mobile experience",
            "Slow customer support"
        ][:random.randint(1, 3)]
        
        competitor.key_products = [
            "Core Platform",
            "Mobile App",
            "API Service",
            "Analytics Dashboard"
        ][:random.randint(2, 4)]
        
        competitor.target_customers = [
            "Small businesses",
            "Enterprise clients",
            "Startups",
            "E-commerce companies"
        ][:random.randint(2, 3)]
        
        competitor.differentiation_factors = [
            "AI-powered features",
            "User-friendly interface",
            "Comprehensive integrations",
            "24/7 support"
        ][:random.randint(2, 3)]
        
        competitor.pricing_strategy = random.choice([
            "Freemium model with premium tiers",
            "Subscription-based pricing",
            "Usage-based pricing",
            "Enterprise licensing"
        ])
    
    async def _calculate_threat_score(self, competitor: ProjectCompetitor):
        """Calculate competitive threat score."""
        # Factors: market share, digital presence, AI readiness, funding
        factors = [
            competitor.market_share_estimate or 5.0,
            (competitor.seo_strength_score or 50) / 100,
            competitor.digital_maturity_score or 0.5,
            0.8 if "$25M" in (competitor.funding_raised or "") else 0.5
        ]
        
        # Weighted average
        weights = [0.3, 0.25, 0.25, 0.2]
        competitor.ai_score = sum(f * w for f, w in zip(factors, weights)) / 100
        
        # Determine threat level
        if competitor.ai_score >= 0.8:
            competitor.threat_level = CompetitorThreatLevel.critical
        elif competitor.ai_score >= 0.6:
            competitor.threat_level = CompetitorThreatLevel.high
        elif competitor.ai_score >= 0.4:
            competitor.threat_level = CompetitorThreatLevel.medium
        else:
            competitor.threat_level = CompetitorThreatLevel.low
    
    async def _calculate_map_position(self, competitor: ProjectCompetitor):
        """Calculate position for visual mapping."""
        # X-axis: Market share / size
        # Y-axis: AI readiness / digital maturity
        
        competitor.map_position_x = (competitor.market_share_estimate or 5.0) / 100
        competitor.map_position_y = competitor.digital_maturity_score or 0.5
        
        # Assign cluster based on threat level
        cluster_map = {
            CompetitorThreatLevel.critical: "high_threat",
            CompetitorThreatLevel.high: "medium_threat", 
            CompetitorThreatLevel.medium: "moderate_threat",
            CompetitorThreatLevel.low: "low_threat"
        }
        competitor.map_cluster_id = cluster_map.get(competitor.threat_level, "moderate_threat")
    
    async def generate_visual_map(self, project_id: int, map_type: str = "scatter") -> CompetitorVisualMap:
        """Generate visual competitor map."""
        
        competitors = self.db.query(ProjectCompetitor).filter(
            and_(
                ProjectCompetitor.project_id == project_id,
                ProjectCompetitor.status == "active",
                ProjectCompetitor.analysis_status == CompetitorAnalysisStatus.completed
            )
        ).all()
        
        if not competitors:
            raise ValueError("No analyzed competitors found for mapping")
        
        # Prepare competitor data for visualization
        competitor_data = []
        for comp in competitors:
            competitor_data.append({
                "id": comp.id,
                "name": comp.company_name or comp.domain,
                "domain": comp.domain,
                "x": comp.map_position_x or 0.5,
                "y": comp.map_position_y or 0.5,
                "size": (comp.ai_score or 0.5) * 100,
                "color": self._get_threat_color(comp.threat_level),
                "threat_level": comp.threat_level,
                "ai_readiness": comp.ai_readiness_level,
                "cluster": comp.map_cluster_id
            })
        
        # Generate clusters
        clusters = self._generate_clusters(competitors)
        
        # Chart configuration
        chart_config = {
            "type": map_type,
            "axes": {
                "x": {"label": "Market Share / Size", "min": 0, "max": 1},
                "y": {"label": "AI Readiness / Digital Maturity", "min": 0, "max": 1}
            },
            "colors": {
                "critical": "#FF4444",
                "high": "#FF8800", 
                "medium": "#FFCC00",
                "low": "#44AA44"
            },
            "interactive": True,
            "tooltips": True
        }
        
        # Generate insights
        insights = self._generate_map_insights(competitors)
        
        return CompetitorVisualMap(
            title=f"Competitive Landscape Map ({len(competitors)} competitors)",
            description="Visual representation of competitors positioned by market share and AI readiness",
            competitors=competitor_data,
            clusters=clusters,
            chart_config=chart_config,
            insights=insights,
            map_type=map_type
        )
    
    def _get_threat_color(self, threat_level: str) -> str:
        """Get color code for threat level."""
        color_map = {
            CompetitorThreatLevel.critical: "#FF4444",
            CompetitorThreatLevel.high: "#FF8800",
            CompetitorThreatLevel.medium: "#FFCC00", 
            CompetitorThreatLevel.low: "#44AA44"
        }
        return color_map.get(threat_level, "#CCCCCC")
    
    def _generate_clusters(self, competitors: List[ProjectCompetitor]) -> List[Dict[str, Any]]:
        """Generate cluster information for visualization."""
        clusters = {}
        
        for comp in competitors:
            cluster_id = comp.map_cluster_id or "unknown"
            if cluster_id not in clusters:
                clusters[cluster_id] = {
                    "id": cluster_id,
                    "name": cluster_id.replace("_", " ").title(),
                    "count": 0,
                    "avg_x": 0,
                    "avg_y": 0,
                    "competitors": []
                }
            
            clusters[cluster_id]["count"] += 1
            clusters[cluster_id]["avg_x"] += comp.map_position_x or 0.5
            clusters[cluster_id]["avg_y"] += comp.map_position_y or 0.5
            clusters[cluster_id]["competitors"].append(comp.id)
        
        # Calculate averages
        for cluster in clusters.values():
            if cluster["count"] > 0:
                cluster["avg_x"] /= cluster["count"]
                cluster["avg_y"] /= cluster["count"]
        
        return list(clusters.values())
    
    def _generate_map_insights(self, competitors: List[ProjectCompetitor]) -> List[str]:
        """Generate insights from competitor mapping."""
        insights = []
        
        # Threat level distribution
        threat_counts = {}
        ai_readiness_counts = {}
        
        for comp in competitors:
            threat_counts[comp.threat_level] = threat_counts.get(comp.threat_level, 0) + 1
            ai_readiness_counts[comp.ai_readiness_level] = ai_readiness_counts.get(comp.ai_readiness_level, 0) + 1
        
        # Generate insights
        total = len(competitors)
        high_threat = threat_counts.get(CompetitorThreatLevel.critical, 0) + threat_counts.get(CompetitorThreatLevel.high, 0)
        
        if high_threat > 0:
            insights.append(f"{high_threat} out of {total} competitors pose a high or critical threat")
        
        expert_ai = ai_readiness_counts.get(AIReadinessLevel.expert, 0)
        if expert_ai > 0:
            insights.append(f"{expert_ai} competitors demonstrate expert-level AI readiness")
        
        if total >= 5:
            insights.append("Competitive landscape shows diverse positioning across market share and AI maturity")
        
        return insights
    
    def _competitor_to_analysis_result(self, competitor: ProjectCompetitor) -> CompetitorAnalysisResult:
        """Convert ProjectCompetitor model to CompetitorAnalysisResult schema."""
        return CompetitorAnalysisResult(
            competitor_id=competitor.id,
            domain=competitor.domain,
            company_name=competitor.company_name,
            analysis_status=competitor.analysis_status,
            ai_score=competitor.ai_score,
            threat_level=competitor.threat_level,
            market_share_estimate=competitor.market_share_estimate,
            revenue_estimate=competitor.revenue_estimate,
            employee_count_range=competitor.employee_count_range,
            funding_raised=competitor.funding_raised,
            founded_year=competitor.founded_year,
            headquarters_location=competitor.headquarters_location,
            website_traffic_estimate=competitor.website_traffic_estimate,
            domain_authority=competitor.domain_authority,
            social_media_followers=competitor.social_media_followers,
            content_frequency=competitor.content_frequency,
            seo_strength_score=competitor.seo_strength_score,
            ai_readiness_level=competitor.ai_readiness_level,
            ai_tools_detected=competitor.ai_tools_detected,
            automation_score=competitor.automation_score,
            digital_maturity_score=competitor.digital_maturity_score,
            strengths=competitor.strengths,
            weaknesses=competitor.weaknesses,
            key_products=competitor.key_products,
            pricing_strategy=competitor.pricing_strategy,
            target_customers=competitor.target_customers,
            differentiation_factors=competitor.differentiation_factors,
            last_analyzed=competitor.last_analyzed,
            analysis_confidence=competitor.analysis_confidence,
            data_freshness_days=competitor.data_freshness_days,
            analysis_duration_seconds=competitor.analysis_duration_seconds,
            error_message=competitor.error_message,
            created_at=competitor.created_at,
            updated_at=competitor.updated_at
        )
    
    async def _emit_analysis_event(self, project_id: int, event_type: str, data: Dict[str, Any]):
        """Emit SSE event for competitor analysis."""
        if self.sse_manager:
            await self.sse_manager.emit_event(
                event_type=event_type,
                data=data,
                project_id=project_id,
                privacy_level="internal"
            )
    
    async def _emit_progress_event(self, project_id: int, competitor_id: int, progress: int, stage: str):
        """Emit progress update event."""
        await self._emit_analysis_event(project_id, "COMPETITOR_ANALYSIS_PROGRESS", {
            "competitor_id": competitor_id,
            "progress_percentage": progress,
            "current_stage": stage
        })




