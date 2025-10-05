"""
Market Explorer Service

AI-powered market analysis with comprehensive competitor mapping,
trend analysis, opportunity identification, and automated insights generation.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from typing import Dict, Any, List, Optional, Tuple
import json
import asyncio
from datetime import datetime, timedelta
import uuid

from app.models.market_explorer import (
    MarketExplorer, MarketCompetitor, MarketTrend, MarketOpportunity,
    MarketSWOT, MarketVisual, MarketDataSource,
    MarketAnalysisStatus, MarketSegment, CompetitorTier, MarketTrendType
)
from app.models.market_research import MarketReport, ReportStatus
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)


class MarketIntelligenceEngine:
    """AI-powered market intelligence gathering and analysis."""
    
    def __init__(self):
        self.data_sources = []
        self.analysis_models = {}
    
    async def analyze_market_landscape(self, market_name: str, segment: str, geography: List[str]) -> Dict[str, Any]:
        """Comprehensive market landscape analysis."""
        
        # Simulate comprehensive market analysis
        market_data = {
            "market_overview": {
                "name": market_name,
                "segment": segment,
                "geography": geography,
                "maturity_stage": "growth",
                "estimated_size": "$2.5B",
                "growth_rate": "12.5%",
                "key_drivers": [
                    "Digital transformation acceleration",
                    "Remote work adoption",
                    "AI/ML integration demand"
                ]
            },
            "competitive_landscape": await self._analyze_competitors(market_name, segment),
            "market_trends": await self._identify_trends(market_name, segment),
            "opportunities": await self._identify_opportunities(market_name, segment),
            "threats": await self._identify_threats(market_name, segment),
            "swot_factors": await self._generate_swot_factors(market_name, segment)
        }
        
        return market_data
    
    async def _analyze_competitors(self, market_name: str, segment: str) -> List[Dict[str, Any]]:
        """Identify and analyze market competitors."""
        
        # Simulated competitor analysis
        competitors = [
            {
                "name": "MarketLeader Corp",
                "tier": CompetitorTier.direct,
                "market_share": 25.5,
                "revenue_estimate": "$500M",
                "strengths": ["Brand recognition", "Distribution network", "R&D capabilities"],
                "weaknesses": ["High pricing", "Slow innovation", "Legacy technology"],
                "threat_level": "high",
                "website_traffic": 2500000,
                "seo_strength": 85.2
            },
            {
                "name": "InnovativeTech Solutions",
                "tier": CompetitorTier.direct,
                "market_share": 18.3,
                "revenue_estimate": "$350M",
                "strengths": ["Technology innovation", "Agile development", "Customer service"],
                "weaknesses": ["Limited market presence", "Funding constraints"],
                "threat_level": "medium",
                "website_traffic": 1800000,
                "seo_strength": 72.8
            },
            {
                "name": "EmergingPlayer Inc",
                "tier": CompetitorTier.emerging,
                "market_share": 5.2,
                "revenue_estimate": "$75M",
                "strengths": ["Disruptive technology", "Low-cost model", "Rapid growth"],
                "weaknesses": ["Unproven scalability", "Limited resources"],
                "threat_level": "medium",
                "website_traffic": 450000,
                "seo_strength": 58.1
            }
        ]
        
        return competitors
    
    async def _identify_trends(self, market_name: str, segment: str) -> List[Dict[str, Any]]:
        """Identify market trends and patterns."""
        
        trends = [
            {
                "name": "AI-Driven Automation",
                "type": MarketTrendType.technological,
                "impact_level": "transformative",
                "adoption_rate": 35.2,
                "growth_rate": 45.8,
                "timeline_months": 18,
                "description": "Increasing adoption of AI and machine learning for process automation",
                "opportunities": ["New product categories", "Efficiency gains", "Cost reduction"],
                "threats": ["Job displacement", "Skill gap", "Technology dependency"]
            },
            {
                "name": "Sustainability Focus",
                "type": MarketTrendType.consumer_behavior,
                "impact_level": "high",
                "adoption_rate": 68.5,
                "growth_rate": 22.3,
                "timeline_months": 24,
                "description": "Growing consumer and business focus on environmental sustainability",
                "opportunities": ["Green products", "ESG compliance", "Brand differentiation"],
                "threats": ["Compliance costs", "Supply chain complexity"]
            },
            {
                "name": "Remote-First Operations",
                "type": MarketTrendType.consumer_behavior,
                "impact_level": "high",
                "adoption_rate": 72.1,
                "growth_rate": 15.6,
                "timeline_months": 12,
                "description": "Permanent shift to remote and hybrid work models",
                "opportunities": ["Digital tools market", "Global talent access", "Cost savings"],
                "threats": ["Cybersecurity risks", "Culture challenges", "Productivity concerns"]
            }
        ]
        
        return trends
    
    async def _identify_opportunities(self, market_name: str, segment: str) -> List[Dict[str, Any]]:
        """Identify market opportunities."""
        
        opportunities = [
            {
                "name": "Underserved SMB Segment",
                "category": "market",
                "market_size": "$450M",
                "revenue_potential": "$50-100M",
                "time_to_market": 8,
                "feasibility_score": 78.5,
                "complexity": "medium",
                "description": "Small and medium businesses lack affordable, comprehensive solutions",
                "required_capabilities": ["SMB-focused product", "Self-service onboarding", "Competitive pricing"],
                "key_risks": ["Price sensitivity", "Feature complexity", "Support requirements"]
            },
            {
                "name": "International Expansion",
                "category": "market",
                "market_size": "$1.2B",
                "revenue_potential": "$100-200M",
                "time_to_market": 18,
                "feasibility_score": 65.2,
                "complexity": "high",
                "description": "Expand to European and Asian markets with localized offerings",
                "required_capabilities": ["Localization", "Regulatory compliance", "Local partnerships"],
                "key_risks": ["Regulatory complexity", "Cultural differences", "Competition"]
            },
            {
                "name": "AI-Powered Analytics",
                "category": "product",
                "market_size": "$300M",
                "revenue_potential": "$30-60M",
                "time_to_market": 12,
                "feasibility_score": 82.3,
                "complexity": "medium",
                "description": "Advanced analytics and predictive insights using AI/ML",
                "required_capabilities": ["AI/ML expertise", "Data infrastructure", "User experience"],
                "key_risks": ["Technology complexity", "Data privacy", "Talent acquisition"]
            }
        ]
        
        return opportunities
    
    async def _identify_threats(self, market_name: str, segment: str) -> List[Dict[str, Any]]:
        """Identify market threats."""
        
        threats = [
            {
                "name": "Big Tech Entry",
                "severity": "high",
                "probability": 0.7,
                "impact": "Market disruption and pricing pressure",
                "timeline": "6-12 months",
                "mitigation": ["Differentiation", "Niche focus", "Partnership strategy"]
            },
            {
                "name": "Economic Downturn",
                "severity": "medium",
                "probability": 0.4,
                "impact": "Reduced customer spending and longer sales cycles",
                "timeline": "12-18 months",
                "mitigation": ["Cost optimization", "Value proposition", "Flexible pricing"]
            },
            {
                "name": "Regulatory Changes",
                "severity": "medium",
                "probability": 0.6,
                "impact": "Compliance costs and operational changes",
                "timeline": "18-24 months",
                "mitigation": ["Proactive compliance", "Industry engagement", "Legal expertise"]
            }
        ]
        
        return threats
    
    async def _generate_swot_factors(self, market_name: str, segment: str) -> Dict[str, List[str]]:
        """Generate SWOT analysis factors."""
        
        return {
            "strengths": [
                "Strong technical expertise and innovation capability",
                "Established customer base and brand recognition",
                "Scalable technology platform and infrastructure",
                "Experienced leadership team and company culture"
            ],
            "weaknesses": [
                "Limited marketing and sales resources",
                "Dependence on key personnel and expertise",
                "Narrow product portfolio and market focus",
                "Insufficient international presence"
            ],
            "opportunities": [
                "Growing market demand and digital transformation",
                "Underserved customer segments and use cases",
                "Strategic partnerships and acquisition targets",
                "Emerging technologies and innovation areas"
            ],
            "threats": [
                "Intense competition from established players",
                "Economic uncertainty and market volatility",
                "Regulatory changes and compliance requirements",
                "Technology disruption and changing customer needs"
            ]
        }


class MarketVisualizationEngine:
    """Generate visual assets for market analysis."""
    
    async def create_competitor_map(self, competitors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create competitive positioning map."""
        
        return {
            "type": "competitor_map",
            "title": "Competitive Landscape Map",
            "config": {
                "chart_type": "bubble_chart",
                "x_axis": "Market Share (%)",
                "y_axis": "Innovation Score",
                "bubble_size": "Revenue ($M)",
                "data_points": [
                    {
                        "name": comp["name"],
                        "x": comp["market_share"],
                        "y": comp.get("seo_strength", 50),
                        "size": float(comp["revenue_estimate"].replace("$", "").replace("M", "")),
                        "tier": comp["tier"]
                    } for comp in competitors
                ]
            }
        }
    
    async def create_trend_analysis_chart(self, trends: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create trend analysis visualization."""
        
        return {
            "type": "trend_chart",
            "title": "Market Trends Analysis",
            "config": {
                "chart_type": "timeline_impact",
                "data_points": [
                    {
                        "name": trend["name"],
                        "impact": trend["impact_level"],
                        "adoption": trend["adoption_rate"],
                        "timeline": trend["timeline_months"],
                        "type": trend["type"]
                    } for trend in trends
                ]
            }
        }
    
    async def create_opportunity_matrix(self, opportunities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create opportunity prioritization matrix."""
        
        return {
            "type": "opportunity_matrix",
            "title": "Market Opportunities Matrix",
            "config": {
                "chart_type": "scatter_plot",
                "x_axis": "Feasibility Score",
                "y_axis": "Revenue Potential ($M)",
                "data_points": [
                    {
                        "name": opp["name"],
                        "x": opp["feasibility_score"],
                        "y": float(opp["revenue_potential"].split("-")[1].replace("M", "").replace("$", "")),
                        "category": opp["category"],
                        "complexity": opp["complexity"]
                    } for opp in opportunities
                ]
            }
        }


class MarketExplorerService:
    """Comprehensive market exploration and analysis service."""
    
    def __init__(self, db: Session):
        self.db = db
        self.intelligence_engine = MarketIntelligenceEngine()
        self.visualization_engine = MarketVisualizationEngine()

    # Market Explorer Management
    
    async def create_market_analysis(self, project_id: int, user_id: int, market_config: Dict[str, Any]) -> MarketExplorer:
        """Create a new comprehensive market analysis."""
        
        market_explorer = MarketExplorer(
            project_id=project_id,
            created_by_id=user_id,
            market_name=market_config["market_name"],
            market_segment=market_config["market_segment"],
            target_geography=market_config["target_geography"],
            market_size_estimate=market_config.get("market_size_estimate"),
            analysis_depth=market_config.get("analysis_depth", "comprehensive"),
            include_competitors=market_config.get("include_competitors", True),
            include_trends=market_config.get("include_trends", True),
            include_opportunities=market_config.get("include_opportunities", True),
            include_threats=market_config.get("include_threats", True),
            include_swot=market_config.get("include_swot", True),
            status=MarketAnalysisStatus.queued
        )
        
        self.db.add(market_explorer)
        self.db.commit()
        self.db.refresh(market_explorer)
        
        # Trigger background analysis
        asyncio.create_task(self._execute_market_analysis(market_explorer.id))
        
        # Send SSE event
        await sse_manager.send_event(
            user_id=user_id,
            event_type=SSEEventType.MARKET_ANALYSIS_STARTED,
            data={
                "explorer_id": market_explorer.explorer_id,
                "market_name": market_explorer.market_name,
                "status": market_explorer.status
            },
            privacy_level=PrivacyLevel.internal
        )
        
        return market_explorer
    
    async def _execute_market_analysis(self, explorer_id: int):
        """Execute comprehensive market analysis in background."""
        
        explorer = self.db.query(MarketExplorer).filter(MarketExplorer.id == explorer_id).first()
        if not explorer:
            return
        
        try:
            start_time = datetime.utcnow()
            
            # Update status to analyzing
            explorer.status = MarketAnalysisStatus.analyzing
            explorer.current_stage = "market_intelligence"
            explorer.progress_percentage = 10
            self.db.commit()
            
            # Send progress update
            await sse_manager.send_event(
                user_id=explorer.created_by_id,
                event_type=SSEEventType.MARKET_ANALYSIS_PROGRESS,
                data={
                    "explorer_id": explorer.explorer_id,
                    "stage": explorer.current_stage,
                    "progress": explorer.progress_percentage
                },
                privacy_level=PrivacyLevel.internal
            )
            
            # 1. Gather market intelligence
            market_data = await self.intelligence_engine.analyze_market_landscape(
                explorer.market_name,
                explorer.market_segment,
                explorer.target_geography
            )
            
            explorer.progress_percentage = 30
            explorer.current_stage = "competitor_analysis"
            self.db.commit()
            
            # 2. Process competitors
            if explorer.include_competitors:
                await self._process_competitors(explorer, market_data["competitive_landscape"])
            
            explorer.progress_percentage = 50
            explorer.current_stage = "trend_analysis"
            self.db.commit()
            
            # 3. Process trends
            if explorer.include_trends:
                await self._process_trends(explorer, market_data["market_trends"])
            
            explorer.progress_percentage = 70
            explorer.current_stage = "opportunity_identification"
            self.db.commit()
            
            # 4. Process opportunities
            if explorer.include_opportunities:
                await self._process_opportunities(explorer, market_data["opportunities"])
            
            explorer.progress_percentage = 85
            explorer.current_stage = "swot_analysis"
            self.db.commit()
            
            # 5. Generate SWOT analysis
            if explorer.include_swot:
                await self._generate_swot_analysis(explorer, market_data["swot_factors"])
            
            explorer.status = MarketAnalysisStatus.generating_insights
            explorer.progress_percentage = 90
            explorer.current_stage = "insights_generation"
            self.db.commit()
            
            # 6. Generate insights and summary
            await self._generate_market_insights(explorer, market_data)
            
            explorer.status = MarketAnalysisStatus.creating_visuals
            explorer.progress_percentage = 95
            explorer.current_stage = "visualization"
            self.db.commit()
            
            # 7. Create visualizations
            await self._create_market_visuals(explorer, market_data)
            
            # Complete analysis
            end_time = datetime.utcnow()
            explorer.status = MarketAnalysisStatus.completed
            explorer.progress_percentage = 100
            explorer.current_stage = "completed"
            explorer.completed_at = end_time
            explorer.analysis_duration_minutes = int((end_time - start_time).total_seconds() / 60)
            explorer.confidence_score = 0.85  # Calculate based on data quality
            explorer.last_updated_data = end_time
            
            self.db.commit()
            
            # Send completion event
            await sse_manager.send_event(
                user_id=explorer.created_by_id,
                event_type=SSEEventType.MARKET_ANALYSIS_COMPLETED,
                data={
                    "explorer_id": explorer.explorer_id,
                    "market_name": explorer.market_name,
                    "duration_minutes": explorer.analysis_duration_minutes,
                    "competitors_found": explorer.total_competitors_found,
                    "trends_identified": explorer.total_trends_identified,
                    "opportunities": explorer.total_opportunities
                },
                privacy_level=PrivacyLevel.internal
            )
            
            logger.info(f"Market analysis completed for explorer {explorer.explorer_id}")
            
        except Exception as e:
            explorer.status = MarketAnalysisStatus.failed
            explorer.error_message = str(e)
            explorer.retry_count += 1
            self.db.commit()
            
            logger.error(f"Market analysis failed for explorer {explorer.explorer_id}: {str(e)}")
            
            # Send failure event
            await sse_manager.send_event(
                user_id=explorer.created_by_id,
                event_type=SSEEventType.MARKET_ANALYSIS_FAILED,
                data={
                    "explorer_id": explorer.explorer_id,
                    "error": str(e)
                },
                privacy_level=PrivacyLevel.internal
            )
    
    async def _process_competitors(self, explorer: MarketExplorer, competitors_data: List[Dict[str, Any]]):
        """Process and store competitor analysis."""
        
        for comp_data in competitors_data:
            competitor = MarketCompetitor(
                market_explorer_id=explorer.id,
                company_name=comp_data["name"],
                competitor_tier=comp_data["tier"],
                market_share_percentage=comp_data.get("market_share"),
                revenue_estimate=comp_data.get("revenue_estimate"),
                strengths=comp_data.get("strengths", []),
                weaknesses=comp_data.get("weaknesses", []),
                competitive_threat_level=comp_data.get("threat_level"),
                website_traffic_estimate=comp_data.get("website_traffic"),
                seo_strength_score=comp_data.get("seo_strength"),
                analysis_confidence=0.8
            )
            
            self.db.add(competitor)
        
        explorer.total_competitors_found = len(competitors_data)
        self.db.commit()
    
    async def _process_trends(self, explorer: MarketExplorer, trends_data: List[Dict[str, Any]]):
        """Process and store trend analysis."""
        
        for trend_data in trends_data:
            trend = MarketTrend(
                market_explorer_id=explorer.id,
                trend_name=trend_data["name"],
                trend_type=trend_data["type"],
                trend_description=trend_data.get("description"),
                impact_level=trend_data.get("impact_level"),
                adoption_rate_percentage=trend_data.get("adoption_rate"),
                growth_rate_percentage=trend_data.get("growth_rate"),
                timeline_months=trend_data.get("timeline_months"),
                opportunities_created=trend_data.get("opportunities", []),
                threats_posed=trend_data.get("threats", []),
                confidence_score=0.75,
                trend_strength="strong"
            )
            
            self.db.add(trend)
        
        explorer.total_trends_identified = len(trends_data)
        self.db.commit()
    
    async def _process_opportunities(self, explorer: MarketExplorer, opportunities_data: List[Dict[str, Any]]):
        """Process and store opportunity analysis."""
        
        for opp_data in opportunities_data:
            opportunity = MarketOpportunity(
                market_explorer_id=explorer.id,
                opportunity_name=opp_data["name"],
                opportunity_description=opp_data.get("description"),
                opportunity_category=opp_data.get("category"),
                market_size_estimate=opp_data.get("market_size"),
                revenue_potential=opp_data.get("revenue_potential"),
                time_to_market_months=opp_data.get("time_to_market"),
                feasibility_score=opp_data.get("feasibility_score"),
                complexity_level=opp_data.get("complexity"),
                required_capabilities=opp_data.get("required_capabilities", []),
                key_risks=opp_data.get("key_risks", []),
                priority_score=opp_data.get("feasibility_score", 50)  # Use feasibility as priority for now
            )
            
            self.db.add(opportunity)
        
        explorer.total_opportunities = len(opportunities_data)
        self.db.commit()
    
    async def _generate_swot_analysis(self, explorer: MarketExplorer, swot_data: Dict[str, List[str]]):
        """Generate and store SWOT analysis."""
        
        swot = MarketSWOT(
            market_explorer_id=explorer.id,
            strengths=swot_data.get("strengths", []),
            weaknesses=swot_data.get("weaknesses", []),
            opportunities=swot_data.get("opportunities", []),
            threats=swot_data.get("threats", []),
            analysis_framework="traditional",
            confidence_level=0.8,
            analysis_depth="comprehensive"
        )
        
        self.db.add(swot)
        self.db.commit()
    
    async def _generate_market_insights(self, explorer: MarketExplorer, market_data: Dict[str, Any]):
        """Generate executive summary and key insights."""
        
        # Generate executive summary
        executive_summary = f"""
        Market Analysis Summary for {explorer.market_name}
        
        The {explorer.market_name} market in {', '.join(explorer.target_geography)} shows strong growth potential 
        with an estimated market size of {market_data['market_overview']['estimated_size']} and 
        growth rate of {market_data['market_overview']['growth_rate']}.
        
        Key findings include {explorer.total_competitors_found} major competitors, 
        {explorer.total_trends_identified} significant market trends, and 
        {explorer.total_opportunities} strategic opportunities identified.
        
        The market is driven by {', '.join(market_data['market_overview']['key_drivers'][:3])}.
        """
        
        # Generate key insights
        key_insights = [
            f"Market is in {market_data['market_overview']['maturity_stage']} stage with {market_data['market_overview']['growth_rate']} growth",
            f"Top competitor holds {max([c.get('market_share', 0) for c in market_data['competitive_landscape']])}% market share",
            f"AI-driven automation is the most transformative trend with 45.8% growth rate",
            f"Underserved SMB segment represents the highest-priority opportunity"
        ]
        
        # Generate recommendations
        recommendations = [
            "Focus on differentiation through AI-powered features and automation",
            "Target underserved SMB segment with affordable, self-service solutions",
            "Invest in sustainability initiatives to align with market trends",
            "Develop strategic partnerships to accelerate market entry"
        ]
        
        # Calculate market scores
        explorer.market_maturity_score = 75.0  # Based on growth stage
        explorer.competition_intensity_score = 68.5  # Based on competitor analysis
        explorer.growth_potential_score = 82.3  # Based on trends and opportunities
        
        explorer.executive_summary = executive_summary.strip()
        explorer.key_insights = key_insights
        explorer.recommendations = recommendations
        
        self.db.commit()
    
    async def _create_market_visuals(self, explorer: MarketExplorer, market_data: Dict[str, Any]):
        """Create visual assets for market analysis."""
        
        visuals_to_create = [
            ("competitor_map", self.visualization_engine.create_competitor_map(market_data["competitive_landscape"])),
            ("trend_chart", self.visualization_engine.create_trend_analysis_chart(market_data["market_trends"])),
            ("opportunity_matrix", self.visualization_engine.create_opportunity_matrix(market_data["opportunities"]))
        ]
        
        for visual_type, visual_config_coro in visuals_to_create:
            visual_config = await visual_config_coro
            
            visual = MarketVisual(
                market_explorer_id=explorer.id,
                visual_type=visual_type,
                title=visual_config["title"],
                description=f"AI-generated {visual_type} for {explorer.market_name} market analysis",
                file_format="json",
                chart_config=visual_config["config"],
                generation_method="ai_generated",
                generation_time_seconds=2.5,
                is_public=False
            )
            
            self.db.add(visual)
        
        self.db.commit()
    
    # Query Methods
    
    def get_market_explorer(self, explorer_id: str, user_id: int) -> Optional[MarketExplorer]:
        """Get market explorer by ID with user access check."""
        
        return self.db.query(MarketExplorer).filter(
            and_(
                MarketExplorer.explorer_id == explorer_id,
                MarketExplorer.created_by_id == user_id
            )
        ).first()
    
    def get_project_market_explorers(self, project_id: int, user_id: int) -> List[MarketExplorer]:
        """Get all market explorers for a project."""
        
        return self.db.query(MarketExplorer).filter(
            and_(
                MarketExplorer.project_id == project_id,
                MarketExplorer.created_by_id == user_id
            )
        ).order_by(desc(MarketExplorer.created_at)).all()
    
    def get_market_competitors(self, explorer_id: str) -> List[MarketCompetitor]:
        """Get competitors for a market analysis."""
        
        explorer = self.db.query(MarketExplorer).filter(
            MarketExplorer.explorer_id == explorer_id
        ).first()
        
        if not explorer:
            return []
        
        return self.db.query(MarketCompetitor).filter(
            MarketCompetitor.market_explorer_id == explorer.id
        ).order_by(desc(MarketCompetitor.market_share_percentage)).all()
    
    def get_market_trends(self, explorer_id: str) -> List[MarketTrend]:
        """Get trends for a market analysis."""
        
        explorer = self.db.query(MarketExplorer).filter(
            MarketExplorer.explorer_id == explorer_id
        ).first()
        
        if not explorer:
            return []
        
        return self.db.query(MarketTrend).filter(
            MarketTrend.market_explorer_id == explorer.id
        ).order_by(desc(MarketTrend.adoption_rate_percentage)).all()
    
    def get_market_opportunities(self, explorer_id: str) -> List[MarketOpportunity]:
        """Get opportunities for a market analysis."""
        
        explorer = self.db.query(MarketExplorer).filter(
            MarketExplorer.explorer_id == explorer_id
        ).first()
        
        if not explorer:
            return []
        
        return self.db.query(MarketOpportunity).filter(
            MarketOpportunity.market_explorer_id == explorer.id
        ).order_by(desc(MarketOpportunity.priority_score)).all()
    
    def get_market_swot(self, explorer_id: str) -> Optional[MarketSWOT]:
        """Get SWOT analysis for a market exploration."""
        
        explorer = self.db.query(MarketExplorer).filter(
            MarketExplorer.explorer_id == explorer_id
        ).first()
        
        if not explorer:
            return None
        
        return self.db.query(MarketSWOT).filter(
            MarketSWOT.market_explorer_id == explorer.id
        ).first()
    
    def get_market_visuals(self, explorer_id: str) -> List[MarketVisual]:
        """Get visual assets for a market analysis."""
        
        explorer = self.db.query(MarketExplorer).filter(
            MarketExplorer.explorer_id == explorer_id
        ).first()
        
        if not explorer:
            return []
        
        return self.db.query(MarketVisual).filter(
            MarketVisual.market_explorer_id == explorer.id
        ).order_by(MarketVisual.created_at).all()
    
    # Legacy compatibility
    async def generate_market_report(self, *, project_id: int, user_id: int, request) -> MarketExplorer:
        """Legacy method - redirects to new market analysis."""
        
        market_config = {
            "market_name": getattr(request, 'market_topic', 'Market Analysis'),
            "market_segment": MarketSegment.other,
            "target_geography": [getattr(request, 'region', 'Global')],
            "analysis_depth": "comprehensive"
        }
        
        return await self.create_market_analysis(project_id, user_id, market_config)

    # Legacy compatibility methods
    def get_report(self, report_id: int) -> Optional[MarketReport]:
        """Legacy method for backward compatibility."""
        return self.db.query(MarketReport).filter(MarketReport.id == report_id).first()

    def get_reports_for_project(self, project_id: int) -> List[MarketReport]:
        """Legacy method for backward compatibility."""
        return self.db.query(MarketReport).filter(MarketReport.project_id == project_id).order_by(MarketReport.created_at.desc()).all()




