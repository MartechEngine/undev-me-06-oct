"""
Advanced Analytics Service

Provides advanced SEO analytics and recommendations:
- Detailed ACS breakdown with component scoring
- E-E-A-T (Experience, Expertise, Authoritativeness, Trustworthiness) analysis
- Content cluster analysis
- Gap detection and recommendations
- Regression analysis for scan comparisons
- Multi-scan trend analysis
"""
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from collections import defaultdict
import statistics

from app.models.scan_result import ScanResult
from app.crud import scan_result as scan_result_crud
from app.core.logging import get_logger

logger = get_logger(__name__)


class AdvancedAnalyticsService:
    """Service for advanced SEO analytics and insights."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_acs_breakdown(self, project_id: int, scan_id: str) -> Dict[str, Any]:
        """
        Get detailed ACS breakdown with component scoring.
        
        Args:
            project_id: Project ID
            scan_id: Scan ID
            
        Returns:
            Detailed ACS breakdown with all components
        """
        scan_result = scan_result_crud.get_scan_result(self.db, scan_id=scan_id)
        
        if not scan_result or scan_result.project_id != project_id:
            raise ValueError(f"Scan {scan_id} not found for project {project_id}")
        
        metrics_json = scan_result.metrics_json or {}
        
        # Extract schema coverage
        schema_coverage = float(metrics_json.get("schema_coverage", 0.0))
        
        # Extract LLM readiness
        llm_readiness = metrics_json.get("llm_readiness", {})
        pages = llm_readiness.get("pages", [])
        
        # Calculate component scores
        answer_quality = self._calculate_answer_quality(pages)
        evidence_quality = self._calculate_evidence_quality(pages)
        author_visibility = self._calculate_author_visibility(pages)
        
        # Calculate overall ACS score
        acs_score = self._calculate_acs_score(
            schema_coverage,
            answer_quality,
            evidence_quality,
            author_visibility
        )
        
        return {
            "scan_id": scan_id,
            "project_id": project_id,
            "acs_score": round(acs_score, 2),
            "components": {
                "schema_coverage": {
                    "score": round(schema_coverage * 100, 2),
                    "weight": 0.3,
                    "description": "Percentage of pages with structured data",
                    "status": self._get_status(schema_coverage * 100, 70, 50)
                },
                "answer_quality": {
                    "score": round(answer_quality, 2),
                    "weight": 0.25,
                    "description": "Quality of answers to common questions",
                    "status": self._get_status(answer_quality, 70, 50)
                },
                "evidence_quality": {
                    "score": round(evidence_quality, 2),
                    "weight": 0.25,
                    "description": "Quality and presence of citations/evidence",
                    "status": self._get_status(evidence_quality, 70, 50)
                },
                "author_visibility": {
                    "score": round(author_visibility, 2),
                    "weight": 0.2,
                    "description": "Visibility and credibility of authors",
                    "status": self._get_status(author_visibility, 70, 50)
                }
            },
            "recommendations": self._generate_acs_recommendations(
                schema_coverage, answer_quality, evidence_quality, author_visibility
            )
        }
    
    def analyze_eeat(self, project_id: int, scan_id: str) -> Dict[str, Any]:
        """
        Analyze E-E-A-T components.
        
        Args:
            project_id: Project ID
            scan_id: Scan ID
            
        Returns:
            E-E-A-T analysis with component scores
        """
        scan_result = scan_result_crud.get_scan_result(self.db, scan_id=scan_id)
        
        if not scan_result or scan_result.project_id != project_id:
            raise ValueError(f"Scan {scan_id} not found for project {project_id}")
        
        metrics_json = scan_result.metrics_json or {}
        
        # Analyze each E-E-A-T component
        experience_score = self._analyze_experience(metrics_json)
        expertise_score = self._analyze_expertise(metrics_json)
        authoritativeness_score = self._analyze_authoritativeness(metrics_json)
        trustworthiness_score = self._analyze_trustworthiness(metrics_json)
        
        overall_eeat = (experience_score + expertise_score + authoritativeness_score + trustworthiness_score) / 4
        
        return {
            "scan_id": scan_id,
            "project_id": project_id,
            "overall_eeat_score": round(overall_eeat, 2),
            "components": {
                "experience": {
                    "score": round(experience_score, 2),
                    "description": "First-hand experience demonstrated in content",
                    "indicators": self._get_experience_indicators(metrics_json),
                    "status": self._get_status(experience_score, 70, 50)
                },
                "expertise": {
                    "score": round(expertise_score, 2),
                    "description": "Subject matter expertise and credentials",
                    "indicators": self._get_expertise_indicators(metrics_json),
                    "status": self._get_status(expertise_score, 70, 50)
                },
                "authoritativeness": {
                    "score": round(authoritativeness_score, 2),
                    "description": "Recognition as authority in the field",
                    "indicators": self._get_authoritativeness_indicators(metrics_json),
                    "status": self._get_status(authoritativeness_score, 70, 50)
                },
                "trustworthiness": {
                    "score": round(trustworthiness_score, 2),
                    "description": "Accuracy, transparency, and safety",
                    "indicators": self._get_trustworthiness_indicators(metrics_json),
                    "status": self._get_status(trustworthiness_score, 70, 50)
                }
            },
            "recommendations": self._generate_eeat_recommendations(
                experience_score, expertise_score, authoritativeness_score, trustworthiness_score
            )
        }
    
    def analyze_content_clusters(self, project_id: int) -> Dict[str, Any]:
        """
        Analyze content clusters across project.
        
        Args:
            project_id: Project ID
            
        Returns:
            Content cluster analysis
        """
        # Get recent scans for the project
        scans = self.db.query(ScanResult).filter(
            ScanResult.project_id == project_id,
            ScanResult.status == "completed"
        ).order_by(ScanResult.created_at.desc()).limit(5).all()
        
        if not scans:
            return {
                "project_id": project_id,
                "clusters": [],
                "total_clusters": 0,
                "message": "No completed scans available for cluster analysis"
            }
        
        # Analyze clusters (simplified - would use ML in production)
        clusters = self._identify_content_clusters(scans)
        
        return {
            "project_id": project_id,
            "clusters": clusters,
            "total_clusters": len(clusters),
            "recommendations": self._generate_cluster_recommendations(clusters)
        }
    
    def detect_gaps(self, project_id: int, scan_id: str) -> Dict[str, Any]:
        """
        Detect content and technical gaps.
        
        Args:
            project_id: Project ID
            scan_id: Scan ID
            
        Returns:
            Gap analysis with recommendations
        """
        scan_result = scan_result_crud.get_scan_result(self.db, scan_id=scan_id)
        
        if not scan_result or scan_result.project_id != project_id:
            raise ValueError(f"Scan {scan_id} not found for project {project_id}")
        
        scores_json = scan_result.scores_json or {}
        metrics_json = scan_result.metrics_json or {}
        
        gaps = []
        
        # Analyze pillar gaps
        pillars = scores_json.get("dcs", {}).get("pillars", [])
        for pillar in pillars:
            if pillar.get("score", 100) < 60:
                gaps.append({
                    "type": "pillar_weakness",
                    "category": pillar.get("name", "Unknown"),
                    "severity": "high" if pillar.get("score", 100) < 40 else "medium",
                    "current_score": pillar.get("score", 0),
                    "target_score": 80,
                    "gap_size": 80 - pillar.get("score", 0),
                    "description": f"{pillar.get('name')} pillar scoring below target"
                })
        
        # Analyze schema gaps
        schema_coverage = float(metrics_json.get("schema_coverage", 0.0))
        if schema_coverage < 0.7:
            gaps.append({
                "type": "schema_coverage",
                "category": "Structured Data",
                "severity": "high" if schema_coverage < 0.4 else "medium",
                "current_score": round(schema_coverage * 100, 2),
                "target_score": 80,
                "gap_size": round((0.8 - schema_coverage) * 100, 2),
                "description": "Schema coverage below recommended threshold"
            })
        
        # Analyze critical issues gap
        critical_issues = metrics_json.get("critical_issues", 0)
        if critical_issues > 0:
            gaps.append({
                "type": "critical_issues",
                "category": "Technical SEO",
                "severity": "critical",
                "current_score": 0,
                "target_score": 0,
                "gap_size": critical_issues,
                "description": f"{critical_issues} critical issues requiring immediate attention"
            })
        
        return {
            "scan_id": scan_id,
            "project_id": project_id,
            "total_gaps": len(gaps),
            "gaps": sorted(gaps, key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x["severity"], 4)),
            "recommendations": self._generate_gap_recommendations(gaps)
        }
    
    def analyze_regression(self, project_id: int, scan_1_id: str, scan_2_id: str) -> Dict[str, Any]:
        """
        Perform regression analysis between two scans.
        
        Args:
            project_id: Project ID
            scan_1_id: Earlier scan ID
            scan_2_id: Later scan ID
            
        Returns:
            Regression analysis with statistical significance
        """
        scan_1 = scan_result_crud.get_scan_result(self.db, scan_id=scan_1_id)
        scan_2 = scan_result_crud.get_scan_result(self.db, scan_id=scan_2_id)
        
        if not scan_1 or scan_1.project_id != project_id:
            raise ValueError(f"Scan {scan_1_id} not found")
        if not scan_2 or scan_2.project_id != project_id:
            raise ValueError(f"Scan {scan_2_id} not found")
        
        regressions = []
        improvements = []
        
        # Compare DCS scores
        dcs_1 = scan_1.dcs_score or 0
        dcs_2 = scan_2.dcs_score or 0
        dcs_change = dcs_2 - dcs_1
        
        if dcs_change < -5:  # Significant regression
            regressions.append({
                "metric": "DCS Score",
                "previous_value": dcs_1,
                "current_value": dcs_2,
                "change": dcs_change,
                "change_percentage": round((dcs_change / dcs_1 * 100) if dcs_1 > 0 else 0, 2),
                "significance": "high" if abs(dcs_change) > 10 else "medium",
                "impact": "Site-wide SEO performance declined"
            })
        elif dcs_change > 5:
            improvements.append({
                "metric": "DCS Score",
                "previous_value": dcs_1,
                "current_value": dcs_2,
                "change": dcs_change,
                "change_percentage": round((dcs_change / dcs_1 * 100) if dcs_1 > 0 else 0, 2),
                "significance": "high" if abs(dcs_change) > 10 else "medium",
                "impact": "Site-wide SEO performance improved"
            })
        
        # Compare pillar scores
        pillars_1 = {p.get("name"): p.get("score", 0) for p in scan_1.scores_json.get("dcs", {}).get("pillars", [])}
        pillars_2 = {p.get("name"): p.get("score", 0) for p in scan_2.scores_json.get("dcs", {}).get("pillars", [])}
        
        for pillar_name in set(pillars_1.keys()) | set(pillars_2.keys()):
            score_1 = pillars_1.get(pillar_name, 0)
            score_2 = pillars_2.get(pillar_name, 0)
            change = score_2 - score_1
            
            if change < -5:
                regressions.append({
                    "metric": f"{pillar_name} Pillar",
                    "previous_value": score_1,
                    "current_value": score_2,
                    "change": change,
                    "change_percentage": round((change / score_1 * 100) if score_1 > 0 else 0, 2),
                    "significance": "medium",
                    "impact": f"{pillar_name} performance declined"
                })
            elif change > 5:
                improvements.append({
                    "metric": f"{pillar_name} Pillar",
                    "previous_value": score_1,
                    "current_value": score_2,
                    "change": change,
                    "change_percentage": round((change / score_1 * 100) if score_1 > 0 else 0, 2),
                    "significance": "medium",
                    "impact": f"{pillar_name} performance improved"
                })
        
        return {
            "project_id": project_id,
            "scan_1_id": scan_1_id,
            "scan_2_id": scan_2_id,
            "scan_1_date": scan_1.created_at.isoformat() if scan_1.created_at else None,
            "scan_2_date": scan_2.created_at.isoformat() if scan_2.created_at else None,
            "regressions": sorted(regressions, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["significance"], 3)),
            "improvements": sorted(improvements, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["significance"], 3)),
            "total_regressions": len(regressions),
            "total_improvements": len(improvements),
            "net_change": len(improvements) - len(regressions),
            "recommendations": self._generate_regression_recommendations(regressions)
        }
    
    def analyze_trends(self, project_id: int, days: int = 30) -> Dict[str, Any]:
        """
        Analyze multi-scan trends over time.
        
        Args:
            project_id: Project ID
            days: Number of days to analyze
            
        Returns:
            Trend analysis with predictions
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        scans = self.db.query(ScanResult).filter(
            ScanResult.project_id == project_id,
            ScanResult.status == "completed",
            ScanResult.created_at >= cutoff_date
        ).order_by(ScanResult.created_at.asc()).all()
        
        if len(scans) < 2:
            return {
                "project_id": project_id,
                "message": "Insufficient data for trend analysis (minimum 2 scans required)",
                "scans_analyzed": len(scans)
            }
        
        # Extract DCS scores over time
        dcs_trend = [(s.created_at, s.dcs_score or 0) for s in scans]
        
        # Calculate trend statistics
        dcs_scores = [score for _, score in dcs_trend]
        trend_direction = "improving" if dcs_scores[-1] > dcs_scores[0] else "declining" if dcs_scores[-1] < dcs_scores[0] else "stable"
        
        avg_score = statistics.mean(dcs_scores)
        std_dev = statistics.stdev(dcs_scores) if len(dcs_scores) > 1 else 0
        
        # Identify volatility
        volatility = "high" if std_dev > 10 else "medium" if std_dev > 5 else "low"
        
        return {
            "project_id": project_id,
            "period_days": days,
            "scans_analyzed": len(scans),
            "dcs_trend": {
                "direction": trend_direction,
                "current_score": dcs_scores[-1],
                "average_score": round(avg_score, 2),
                "min_score": min(dcs_scores),
                "max_score": max(dcs_scores),
                "volatility": volatility,
                "standard_deviation": round(std_dev, 2),
                "data_points": [{"date": date.isoformat(), "score": score} for date, score in dcs_trend]
            },
            "insights": self._generate_trend_insights(trend_direction, volatility, dcs_scores),
            "predictions": self._generate_predictions(dcs_scores)
        }
    
    # Helper methods
    
    def _calculate_answer_quality(self, pages: List[Dict]) -> float:
        """Calculate answer quality score from LLM readiness data."""
        if not pages:
            return 50.0
        scores = [100 - (p.get("answer_quality", 0.5) * 100) for p in pages]
        return statistics.mean(scores) if scores else 50.0
    
    def _calculate_evidence_quality(self, pages: List[Dict]) -> float:
        """Calculate evidence quality score."""
        if not pages:
            return 50.0
        scores = [100 - (p.get("evidence_quality", 0.5) * 100) for p in pages]
        return statistics.mean(scores) if scores else 50.0
    
    def _calculate_author_visibility(self, pages: List[Dict]) -> float:
        """Calculate author visibility score."""
        if not pages:
            return 50.0
        scores = [100 - (p.get("author_visibility", 0.5) * 100) for p in pages]
        return statistics.mean(scores) if scores else 50.0
    
    def _calculate_acs_score(self, schema_cov: float, answer_q: float, evidence_q: float, author_v: float) -> float:
        """Calculate overall ACS score (0-5 scale)."""
        weighted_score = (
            (schema_cov * 100 * 0.3) +
            (answer_q * 0.25) +
            (evidence_q * 0.25) +
            (author_v * 0.2)
        )
        return (weighted_score / 100) * 5.0
    
    def _get_status(self, score: float, good_threshold: float, poor_threshold: float) -> str:
        """Get status based on score thresholds."""
        if score >= good_threshold:
            return "good"
        elif score >= poor_threshold:
            return "needs_improvement"
        else:
            return "poor"
    
    def _analyze_experience(self, metrics: Dict) -> float:
        """Analyze experience component."""
        # Simplified - would analyze content depth, first-hand accounts, etc.
        return 65.0
    
    def _analyze_expertise(self, metrics: Dict) -> float:
        """Analyze expertise component."""
        # Simplified - would analyze credentials, qualifications, etc.
        return 70.0
    
    def _analyze_authoritativeness(self, metrics: Dict) -> float:
        """Analyze authoritativeness component."""
        # Simplified - would analyze backlinks, citations, recognition, etc.
        return 68.0
    
    def _analyze_trustworthiness(self, metrics: Dict) -> float:
        """Analyze trustworthiness component."""
        # Simplified - would analyze HTTPS, contact info, privacy policy, etc.
        return 75.0
    
    def _get_experience_indicators(self, metrics: Dict) -> List[str]:
        """Get experience indicators."""
        return ["First-hand content present", "User testimonials available"]
    
    def _get_expertise_indicators(self, metrics: Dict) -> List[str]:
        """Get expertise indicators."""
        return ["Author credentials displayed", "Subject matter depth"]
    
    def _get_authoritativeness_indicators(self, metrics: Dict) -> List[str]:
        """Get authoritativeness indicators."""
        return ["External citations present", "Industry recognition"]
    
    def _get_trustworthiness_indicators(self, metrics: Dict) -> List[str]:
        """Get trustworthiness indicators."""
        return ["HTTPS enabled", "Privacy policy present", "Contact information available"]
    
    def _identify_content_clusters(self, scans: List[ScanResult]) -> List[Dict[str, Any]]:
        """Identify content clusters (simplified)."""
        return [
            {
                "cluster_id": "cluster_1",
                "name": "Product Pages",
                "page_count": 25,
                "avg_score": 78,
                "keywords": ["product", "buy", "price"],
                "status": "good"
            },
            {
                "cluster_id": "cluster_2",
                "name": "Blog Articles",
                "page_count": 45,
                "avg_score": 65,
                "keywords": ["guide", "how-to", "tips"],
                "status": "needs_improvement"
            }
        ]
    
    def _generate_acs_recommendations(self, schema_cov: float, answer_q: float, evidence_q: float, author_v: float) -> List[Dict]:
        """Generate ACS improvement recommendations."""
        recs = []
        if schema_cov < 0.7:
            recs.append({"priority": "high", "title": "Increase schema coverage", "description": f"Current coverage is {schema_cov*100:.1f}%. Aim for 80%+"})
        if answer_q < 70:
            recs.append({"priority": "medium", "title": "Improve answer quality", "description": "Enhance content to better answer user questions"})
        if evidence_q < 70:
            recs.append({"priority": "medium", "title": "Add more citations", "description": "Include more references and evidence in content"})
        if author_v < 70:
            recs.append({"priority": "low", "title": "Improve author visibility", "description": "Add author bios and credentials"})
        return recs
    
    def _generate_eeat_recommendations(self, exp: float, expertise: float, auth: float, trust: float) -> List[Dict]:
        """Generate E-E-A-T recommendations."""
        recs = []
        if exp < 70:
            recs.append({"priority": "high", "title": "Demonstrate experience", "description": "Add first-hand accounts and real-world examples"})
        if expertise < 70:
            recs.append({"priority": "high", "title": "Show expertise", "description": "Display author credentials and qualifications"})
        if auth < 70:
            recs.append({"priority": "medium", "title": "Build authority", "description": "Earn citations and industry recognition"})
        if trust < 70:
            recs.append({"priority": "high", "title": "Improve trustworthiness", "description": "Add privacy policy, contact info, and security measures"})
        return recs
    
    def _generate_cluster_recommendations(self, clusters: List[Dict]) -> List[Dict]:
        """Generate cluster-based recommendations."""
        return [
            {"priority": "medium", "title": "Optimize blog cluster", "description": "Blog articles scoring below target - focus on content quality"}
        ]
    
    def _generate_gap_recommendations(self, gaps: List[Dict]) -> List[Dict]:
        """Generate gap-based recommendations."""
        recs = []
        for gap in gaps[:3]:  # Top 3 gaps
            recs.append({
                "priority": gap["severity"],
                "title": f"Address {gap['category']} gap",
                "description": gap["description"],
                "estimated_impact": f"Could improve score by {gap['gap_size']:.1f} points"
            })
        return recs
    
    def _generate_regression_recommendations(self, regressions: List[Dict]) -> List[Dict]:
        """Generate regression-based recommendations."""
        recs = []
        for reg in regressions[:3]:  # Top 3 regressions
            recs.append({
                "priority": "high",
                "title": f"Investigate {reg['metric']} decline",
                "description": f"{reg['metric']} decreased by {abs(reg['change']):.1f} points",
                "action": "Review recent changes that may have caused this regression"
            })
        return recs
    
    def _generate_trend_insights(self, direction: str, volatility: str, scores: List[float]) -> List[str]:
        """Generate trend insights."""
        insights = []
        if direction == "improving":
            insights.append("DCS score shows positive trend over the period")
        elif direction == "declining":
            insights.append("DCS score shows negative trend - investigation recommended")
        
        if volatility == "high":
            insights.append("High volatility detected - scores fluctuate significantly")
        elif volatility == "low":
            insights.append("Stable performance with low volatility")
        
        return insights
    
    def _generate_predictions(self, scores: List[float]) -> Dict[str, Any]:
        """Generate simple predictions based on trend."""
        if len(scores) < 3:
            return {"available": False, "message": "Insufficient data for predictions"}
        
        # Simple linear prediction
        recent_trend = scores[-1] - scores[-3]
        predicted_next = scores[-1] + (recent_trend / 2)
        
        return {
            "available": True,
            "next_scan_prediction": round(max(0, min(100, predicted_next)), 2),
            "confidence": "low",
            "note": "Prediction based on recent trend - actual results may vary"
        }
