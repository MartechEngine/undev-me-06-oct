"""
DCS (Digital Content Score) Scoring Service

Implements the comprehensive scoring algorithm based on the DCS rules catalog.
Calculates weighted scores across technical, content, authority, experience, and schema pillars.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import yaml
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.models.project import Project
from app.models.scan_result import ScanResult
from app.models.gsc_performance import GSCPerformance

logger = get_logger(__name__)


class RuleCatalog:
    """Manages DCS rules and provides rule lookup functionality."""
    
    def __init__(self):
        self.rules = {}
        self.pillars = {}
        self._load_rules()
    
    def _load_rules(self):
        """Load DCS rules from configuration file."""
        try:
            rules_path = Path(__file__).parent.parent / "config" / "dcs_rules.yaml"
            with open(rules_path, 'r') as f:
                config = yaml.safe_load(f)
            
            self.rules = config
            self.pillars = config.get("pillars", {})
            logger.info(f"Loaded DCS rules version {config.get('version', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to load DCS rules: {e}")
            self.rules = {}
            self.pillars = {}
    
    def get_rule_by_name(self, pillar_name: str, rule_name: str) -> Optional[Dict[str, Any]]:
        """Get a specific rule by pillar and rule name."""
        pillar = self.pillars.get(pillar_name, {})
        rules = pillar.get("rules", {})
        return rules.get(rule_name)
    
    def get_pillar_weight(self, pillar_name: str) -> float:
        """Get the weight for a specific pillar."""
        pillar = self.pillars.get(pillar_name, {})
        return pillar.get("weight", 0.0)
    
    def get_all_pillars(self) -> Dict[str, Any]:
        """Get all pillars and their configurations."""
        return self.pillars


class DCScoringService:
    """Service for calculating Digital Content Scores."""
    
    def __init__(self, db: Session):
        self.db = db
        self.rule_catalog = RuleCatalog()
    
    async def calculate_project_dcs(self, project_id: int) -> Dict[str, Any]:
        """
        Calculate comprehensive DCS score for a project.
        Returns detailed breakdown with pillar scores and recommendations.
        """
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Get latest scan data
        scan_data = await self._gather_scan_data(project_id)
        
        # Calculate pillar scores
        pillar_scores = {}
        rule_breakdown = {}
        
        for pillar_name, pillar_config in self.rule_catalog.get_all_pillars().items():
            pillar_score, pillar_rules = await self._calculate_pillar_score(
                pillar_name, pillar_config, scan_data
            )
            pillar_scores[pillar_name] = {
                "score": pillar_score,
                "weight": pillar_config.get("weight", 0.0),
                "weighted_score": pillar_score * pillar_config.get("weight", 0.0)
            }
            rule_breakdown[pillar_name] = pillar_rules
        
        # Calculate overall score
        overall_score = sum(
            scores["weighted_score"] for scores in pillar_scores.values()
        )
        
        # Generate recommendations
        recommendations = await self._generate_recommendations(pillar_scores, rule_breakdown)
        
        return {
            "project_id": project_id,
            "overall_score": round(overall_score, 1),
            "pillar_scores": pillar_scores,
            "rule_breakdown": rule_breakdown,
            "recommendations": recommendations,
            "calculated_at": datetime.utcnow().isoformat(),
            "scoring_version": self.rule_catalog.rules.get("scoring_version", "unknown")
        }
    
    async def _gather_scan_data(self, project_id: int) -> Dict[str, Any]:
        """Gather all relevant scan data for DCS calculation."""
        # Get latest scan results by type
        scan_results = {}
        
        scan_types = ["technical", "performance", "crawl", "content", "backlinks", "serp"]
        for scan_type in scan_types:
            latest_scan = self.db.query(ScanResult).filter(
                ScanResult.project_id == project_id,
                ScanResult.scan_type == scan_type
            ).order_by(ScanResult.created_at.desc()).first()
            
            if latest_scan:
                scan_results[scan_type] = latest_scan.result_data
        
        # Get GSC data
        gsc_data = self.db.query(GSCPerformance).filter(
            GSCPerformance.project_id == project_id
        ).order_by(GSCPerformance.date.desc()).limit(30).all()
        
        scan_results["gsc"] = {
            "total_clicks": sum(g.clicks for g in gsc_data),
            "total_impressions": sum(g.impressions for g in gsc_data),
            "avg_ctr": sum(g.ctr for g in gsc_data) / len(gsc_data) if gsc_data else 0,
            "avg_position": sum(g.position for g in gsc_data) / len(gsc_data) if gsc_data else 0
        }
        
        return scan_results
    
    async def _calculate_pillar_score(
        self, 
        pillar_name: str, 
        pillar_config: Dict[str, Any], 
        scan_data: Dict[str, Any]
    ) -> tuple[float, Dict[str, Any]]:
        """Calculate score for a specific pillar."""
        rules = pillar_config.get("rules", {})
        rule_scores = {}
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for rule_name, rule_config in rules.items():
            try:
                rule_score = await self._calculate_rule_score(rule_config, scan_data)
                rule_weight = rule_config.get("weight", 0.0)
                
                rule_scores[rule_name] = {
                    "score": rule_score,
                    "weight": rule_weight,
                    "weighted_score": rule_score * rule_weight,
                    "source": rule_config.get("source", "unknown"),
                    "description": rule_config.get("description", "")
                }
                
                total_weighted_score += rule_score * rule_weight
                total_weight += rule_weight
                
            except Exception as e:
                logger.error(f"Failed to calculate rule {rule_name}: {e}")
                rule_scores[rule_name] = {
                    "score": 0,
                    "weight": rule_config.get("weight", 0.0),
                    "weighted_score": 0,
                    "error": str(e)
                }
        
        pillar_score = total_weighted_score / total_weight if total_weight > 0 else 0
        return round(pillar_score, 1), rule_scores
    
    async def _calculate_rule_score(self, rule_config: Dict[str, Any], scan_data: Dict[str, Any]) -> float:
        """Calculate score for a specific rule."""
        source = rule_config.get("source", "")
        formula = rule_config.get("formula", "direct_value")
        rule_range = rule_config.get("range", [0, 100])
        
        # Get source data
        source_data = scan_data.get(source, {})
        
        if not source_data:
            logger.warning(f"No data available for source: {source}")
            return 0.0
        
        # Apply formula
        try:
            if formula == "direct_value":
                score = source_data.get("score", 0)
            elif formula == "crawlable_ratio * 100":
                crawlable = source_data.get("crawlable_pages", 0)
                total = source_data.get("total_pages", 1)
                score = (crawlable / total) * 100 if total > 0 else 0
            elif formula == "pages_with_title / total_pages * 100":
                with_title = source_data.get("pages_with_title", 0)
                total = source_data.get("total_pages", 1)
                score = (with_title / total) * 100 if total > 0 else 0
            elif formula == "pages_with_meta / total_pages * 100":
                with_meta = source_data.get("pages_with_meta", 0)
                total = source_data.get("total_pages", 1)
                score = (with_meta / total) * 100 if total > 0 else 0
            elif formula == "min(100, avg_content_length / 1000)":
                avg_length = source_data.get("avg_content_length", 0)
                score = min(100, avg_length / 1000)
            elif formula == "max(0, 100 - avg_position * 10)":
                avg_position = source_data.get("avg_position", 10)
                score = max(0, 100 - avg_position * 10)
            elif formula == "min(100, backlinks_count / 10)":
                backlinks = source_data.get("backlinks_count", 0)
                score = min(100, backlinks / 10)
            elif formula == "min(100, total_clicks / 100)":
                clicks = source_data.get("total_clicks", 0)
                score = min(100, clicks / 100)
            elif formula == "pages_with_schema / total_pages * 100":
                with_schema = source_data.get("pages_with_schema", 0)
                total = source_data.get("total_pages", 1)
                score = (with_schema / total) * 100 if total > 0 else 0
            else:
                logger.warning(f"Unknown formula: {formula}")
                score = 0
            
            # Clamp to range
            min_val, max_val = rule_range
            score = max(min_val, min(max_val, score))
            
            return float(score)
            
        except Exception as e:
            logger.error(f"Formula calculation failed for {formula}: {e}")
            return 0.0
    
    async def _generate_recommendations(
        self, 
        pillar_scores: Dict[str, Any], 
        rule_breakdown: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on scores."""
        recommendations = []
        
        # Identify low-scoring pillars and rules
        for pillar_name, pillar_data in pillar_scores.items():
            if pillar_data["score"] < 70:  # Threshold for recommendations
                pillar_rules = rule_breakdown.get(pillar_name, {})
                
                # Find worst performing rules in this pillar
                low_rules = [
                    (rule_name, rule_data) 
                    for rule_name, rule_data in pillar_rules.items()
                    if rule_data.get("score", 0) < 60
                ]
                
                for rule_name, rule_data in low_rules:
                    recommendation = await self._generate_rule_recommendation(
                        pillar_name, rule_name, rule_data
                    )
                    if recommendation:
                        recommendations.append(recommendation)
        
        # Sort by impact (pillar weight * score deficit)
        recommendations.sort(key=lambda x: x.get("impact_score", 0), reverse=True)
        
        return recommendations[:10]  # Top 10 recommendations
    
    async def _generate_rule_recommendation(
        self, 
        pillar_name: str, 
        rule_name: str, 
        rule_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Generate a specific recommendation for a rule."""
        score = rule_data.get("score", 0)
        description = rule_data.get("description", "")
        
        # Rule-specific recommendations
        recommendations_map = {
            "performance_score": {
                "title": "Improve Page Performance",
                "description": "Optimize images, minify CSS/JS, enable compression, and use a CDN",
                "priority": "high",
                "effort": "medium"
            },
            "mobile_friendly": {
                "title": "Enhance Mobile Experience",
                "description": "Implement responsive design and fix mobile usability issues",
                "priority": "high",
                "effort": "medium"
            },
            "title_presence": {
                "title": "Add Missing Title Tags",
                "description": "Ensure all pages have unique, descriptive title tags",
                "priority": "high",
                "effort": "low"
            },
            "meta_description": {
                "title": "Add Meta Descriptions",
                "description": "Write compelling meta descriptions for pages missing them",
                "priority": "medium",
                "effort": "low"
            },
            "structured_data": {
                "title": "Implement Structured Data",
                "description": "Add schema markup to improve search result appearance",
                "priority": "medium",
                "effort": "medium"
            }
        }
        
        template = recommendations_map.get(rule_name)
        if not template:
            return None
        
        return {
            "pillar": pillar_name,
            "rule": rule_name,
            "current_score": score,
            "title": template["title"],
            "description": template["description"],
            "priority": template["priority"],
            "effort": template["effort"],
            "impact_score": (100 - score) * rule_data.get("weight", 0.0),
            "source": rule_data.get("source", "")
        }
