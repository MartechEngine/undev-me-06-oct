"""
AI Summary Service

Generates AI-powered narrative summaries of scan results including:
- Overall scan narrative with evidence citations
- What improved vs what regressed analysis
- Top 3 prioritized recommendations
- Evidence-backed insights
"""
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import json

from app.models.scan_result import ScanResult
from app.crud import scan_result as scan_result_crud
from app.services.vertex_ai_service import VertexAIService
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class AISummaryService:
    """Service for generating AI-powered scan summaries."""
    
    def __init__(self, db: Session):
        self.db = db
        self.ai_service = VertexAIService()
    
    async def generate_summary(
        self,
        project_id: int,
        scan_id: str,
        include_evidence: bool = True,
        compare_with_previous: bool = True
    ) -> Dict[str, Any]:
        """
        Generate comprehensive AI summary for a scan.
        
        Args:
            project_id: Project ID
            scan_id: Scan ID to summarize
            include_evidence: Include evidence citations
            compare_with_previous: Compare with previous scan
            
        Returns:
            AI-generated summary with narrative, improvements, regressions, and recommendations
        """
        # Fetch scan result
        scan_result = scan_result_crud.get_scan_result(self.db, scan_id=scan_id)
        
        if not scan_result or scan_result.project_id != project_id:
            raise ValueError(f"Scan {scan_id} not found for project {project_id}")
        
        # Get previous scan for comparison if requested
        previous_scan = None
        if compare_with_previous:
            previous_scan = self._get_previous_scan(project_id, scan_result.created_at)
        
        # Extract scan data
        scan_data = self._extract_scan_data(scan_result)
        previous_data = self._extract_scan_data(previous_scan) if previous_scan else None
        
        # Generate narrative summary
        narrative = await self._generate_narrative(scan_data, previous_data)
        
        # Analyze improvements and regressions
        improvements, regressions = self._analyze_changes(scan_data, previous_data)
        
        # Generate top recommendations
        recommendations = self._generate_recommendations(scan_data, improvements, regressions)
        
        # Extract evidence citations
        evidence_citations = self._extract_evidence_citations(scan_result) if include_evidence else []
        
        return {
            "scan_id": scan_id,
            "project_id": project_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "narrative": {
                "summary": narrative,
                "word_count": len(narrative.split()),
                "key_findings": self._extract_key_findings(scan_data),
            },
            "improvements": improvements,
            "regressions": regressions,
            "recommendations": recommendations[:3],  # Top 3
            "evidence_citations": evidence_citations,
            "metadata": {
                "scan_type": scan_result.scan_type,
                "pages_analyzed": scan_data.get("pages_analyzed", 0),
                "total_issues": scan_data.get("total_issues", 0),
                "critical_issues": scan_data.get("critical_issues", 0),
                "dcs_score": scan_data.get("dcs_score", 0),
                "acs_score": scan_data.get("acs_score", 0),
                "compared_with_previous": previous_scan is not None,
                "previous_scan_id": previous_scan.scan_id if previous_scan else None,
            }
        }
    
    def _get_previous_scan(self, project_id: int, current_scan_date: datetime) -> Optional[ScanResult]:
        """Get the most recent completed scan before the current one."""
        return self.db.query(ScanResult).filter(
            ScanResult.project_id == project_id,
            ScanResult.status == "completed",
            ScanResult.created_at < current_scan_date
        ).order_by(ScanResult.created_at.desc()).first()
    
    def _extract_scan_data(self, scan_result: Optional[ScanResult]) -> Dict[str, Any]:
        """Extract relevant data from scan result."""
        if not scan_result:
            return {}
        
        scores_json = scan_result.scores_json or {}
        metrics_json = scan_result.metrics_json or {}
        
        # Extract DCS score
        dcs_score = scan_result.dcs_score or 0
        if not dcs_score and scores_json:
            dcs_score = scores_json.get("dcs", {}).get("overall", 0)
        
        # Extract pillar scores
        pillars = {}
        if scores_json.get("dcs", {}).get("pillars"):
            for pillar in scores_json["dcs"]["pillars"]:
                pillars[pillar.get("name", "unknown")] = pillar.get("score", 0)
        
        # Extract ACS data
        acs_score = 0
        schema_coverage = 0
        if metrics_json:
            schema_coverage = metrics_json.get("schema_coverage", 0)
            llm_readiness = metrics_json.get("llm_readiness", {})
            # Calculate basic ACS score
            if schema_coverage:
                acs_score = schema_coverage * 5.0  # Simple 0-5 scale
        
        return {
            "scan_id": scan_result.scan_id,
            "scan_type": scan_result.scan_type,
            "status": scan_result.status,
            "dcs_score": dcs_score,
            "acs_score": acs_score,
            "pillars": pillars,
            "schema_coverage": schema_coverage,
            "pages_analyzed": metrics_json.get("pages_analyzed", 0),
            "total_issues": metrics_json.get("total_issues", 0),
            "critical_issues": metrics_json.get("critical_issues", 0),
            "credits_spent": metrics_json.get("credits_spent", 0),
            "created_at": scan_result.created_at.isoformat() if scan_result.created_at else None,
        }
    
    async def _generate_narrative(
        self,
        current_data: Dict[str, Any],
        previous_data: Optional[Dict[str, Any]]
    ) -> str:
        """Generate AI narrative summary."""
        if not current_data:
            return "No scan data available for summary generation."
        
        # Build prompt for AI
        prompt = self._build_narrative_prompt(current_data, previous_data)
        
        try:
            # Use Vertex AI or local LLM to generate narrative
            if settings.USE_LOCAL_LLM:
                narrative = await self.ai_service.generate_text_local(
                    prompt=prompt,
                    max_tokens=500,
                    temperature=0.7
                )
            else:
                narrative = await self.ai_service.generate_text(
                    prompt=prompt,
                    max_tokens=500,
                    temperature=0.7
                )
            
            return narrative.strip()
        except Exception as e:
            logger.error(f"Failed to generate AI narrative: {e}")
            # Fallback to template-based summary
            return self._generate_template_narrative(current_data, previous_data)
    
    def _build_narrative_prompt(
        self,
        current_data: Dict[str, Any],
        previous_data: Optional[Dict[str, Any]]
    ) -> str:
        """Build prompt for AI narrative generation."""
        dcs_score = current_data.get("dcs_score", 0)
        acs_score = current_data.get("acs_score", 0)
        total_issues = current_data.get("total_issues", 0)
        critical_issues = current_data.get("critical_issues", 0)
        pages = current_data.get("pages_analyzed", 0)
        
        prompt = f"""Generate a concise, professional SEO scan summary (2-3 paragraphs) based on this data:

Current Scan:
- DCS Score: {dcs_score:.1f}/100
- ACS Score: {acs_score:.1f}/5
- Pages Analyzed: {pages}
- Total Issues: {total_issues}
- Critical Issues: {critical_issues}
- Pillar Scores: {json.dumps(current_data.get('pillars', {}), indent=2)}
"""
        
        if previous_data:
            prev_dcs = previous_data.get("dcs_score", 0)
            prev_acs = previous_data.get("acs_score", 0)
            dcs_change = dcs_score - prev_dcs
            acs_change = acs_score - prev_acs
            
            prompt += f"""
Previous Scan Comparison:
- DCS Change: {dcs_change:+.1f} points
- ACS Change: {acs_change:+.1f} points
"""
        
        prompt += """
Write a professional summary that:
1. Highlights the overall site health and key scores
2. Mentions significant changes from the previous scan (if available)
3. Identifies the most critical areas needing attention
4. Uses clear, actionable language for SEO professionals

Keep it concise and data-driven."""
        
        return prompt
    
    def _generate_template_narrative(
        self,
        current_data: Dict[str, Any],
        previous_data: Optional[Dict[str, Any]]
    ) -> str:
        """Generate template-based narrative as fallback."""
        dcs_score = current_data.get("dcs_score", 0)
        acs_score = current_data.get("acs_score", 0)
        total_issues = current_data.get("total_issues", 0)
        critical_issues = current_data.get("critical_issues", 0)
        pages = current_data.get("pages_analyzed", 0)
        
        # Determine health status
        if dcs_score >= 80:
            health = "excellent"
        elif dcs_score >= 60:
            health = "good"
        elif dcs_score >= 40:
            health = "fair"
        else:
            health = "needs improvement"
        
        narrative = f"Your site scan analyzed {pages} pages and achieved a DCS score of {dcs_score:.1f}/100, indicating {health} overall SEO health. "
        
        if acs_score > 0:
            narrative += f"The AI Citation Score of {acs_score:.1f}/5 shows your site's readiness for AI-powered search engines. "
        
        if critical_issues > 0:
            narrative += f"There are {critical_issues} critical issues requiring immediate attention out of {total_issues} total issues identified. "
        
        if previous_data:
            prev_dcs = previous_data.get("dcs_score", 0)
            dcs_change = dcs_score - prev_dcs
            
            if dcs_change > 5:
                narrative += f"Your DCS score improved by {dcs_change:.1f} points since the last scan, showing positive progress. "
            elif dcs_change < -5:
                narrative += f"Your DCS score decreased by {abs(dcs_change):.1f} points since the last scan, indicating areas that need attention. "
        
        # Analyze pillars
        pillars = current_data.get("pillars", {})
        if pillars:
            weak_pillars = [name for name, score in pillars.items() if score < 60]
            if weak_pillars:
                narrative += f"Focus areas include {', '.join(weak_pillars[:2])} which scored below 60. "
        
        return narrative
    
    def _analyze_changes(
        self,
        current_data: Dict[str, Any],
        previous_data: Optional[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Analyze improvements and regressions."""
        improvements = []
        regressions = []
        
        if not previous_data:
            return improvements, regressions
        
        # Compare DCS score
        dcs_change = current_data.get("dcs_score", 0) - previous_data.get("dcs_score", 0)
        if dcs_change > 2:
            improvements.append({
                "category": "Overall DCS Score",
                "change": f"+{dcs_change:.1f} points",
                "impact": "high",
                "description": f"DCS score improved from {previous_data.get('dcs_score', 0):.1f} to {current_data.get('dcs_score', 0):.1f}"
            })
        elif dcs_change < -2:
            regressions.append({
                "category": "Overall DCS Score",
                "change": f"{dcs_change:.1f} points",
                "impact": "high",
                "description": f"DCS score decreased from {previous_data.get('dcs_score', 0):.1f} to {current_data.get('dcs_score', 0):.1f}"
            })
        
        # Compare pillars
        current_pillars = current_data.get("pillars", {})
        previous_pillars = previous_data.get("pillars", {})
        
        for pillar_name in set(current_pillars.keys()) | set(previous_pillars.keys()):
            current_score = current_pillars.get(pillar_name, 0)
            previous_score = previous_pillars.get(pillar_name, 0)
            change = current_score - previous_score
            
            if change > 5:
                improvements.append({
                    "category": f"{pillar_name} Pillar",
                    "change": f"+{change:.1f} points",
                    "impact": "medium",
                    "description": f"{pillar_name} improved from {previous_score:.1f} to {current_score:.1f}"
                })
            elif change < -5:
                regressions.append({
                    "category": f"{pillar_name} Pillar",
                    "change": f"{change:.1f} points",
                    "impact": "medium",
                    "description": f"{pillar_name} decreased from {previous_score:.1f} to {current_score:.1f}"
                })
        
        # Compare issue counts
        current_critical = current_data.get("critical_issues", 0)
        previous_critical = previous_data.get("critical_issues", 0)
        critical_change = current_critical - previous_critical
        
        if critical_change < -2:
            improvements.append({
                "category": "Critical Issues",
                "change": f"{abs(critical_change)} fewer issues",
                "impact": "high",
                "description": f"Critical issues reduced from {previous_critical} to {current_critical}"
            })
        elif critical_change > 2:
            regressions.append({
                "category": "Critical Issues",
                "change": f"{critical_change} more issues",
                "impact": "high",
                "description": f"Critical issues increased from {previous_critical} to {current_critical}"
            })
        
        # Sort by impact
        improvements.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["impact"], 3))
        regressions.sort(key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["impact"], 3))
        
        return improvements[:5], regressions[:5]  # Top 5 each
    
    def _generate_recommendations(
        self,
        current_data: Dict[str, Any],
        improvements: List[Dict[str, Any]],
        regressions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate top prioritized recommendations."""
        recommendations = []
        
        # Address critical issues first
        critical_issues = current_data.get("critical_issues", 0)
        if critical_issues > 0:
            recommendations.append({
                "id": "rec_critical_issues",
                "title": f"Address {critical_issues} critical issues immediately",
                "priority": "high",
                "description": "Critical issues can significantly impact SEO performance and should be resolved as soon as possible.",
                "estimated_impact": "High - Could improve DCS by 10-15 points",
                "module_link": "issues?severity=critical"
            })
        
        # Address regressions
        if regressions:
            top_regression = regressions[0]
            recommendations.append({
                "id": "rec_regression",
                "title": f"Investigate {top_regression['category']} regression",
                "priority": "high",
                "description": f"{top_regression['description']}. Review recent changes that may have caused this decline.",
                "estimated_impact": "Medium - Restore previous performance levels",
                "module_link": "history-compare"
            })
        
        # Improve weak pillars
        pillars = current_data.get("pillars", {})
        weak_pillars = [(name, score) for name, score in pillars.items() if score < 60]
        weak_pillars.sort(key=lambda x: x[1])  # Sort by score ascending
        
        if weak_pillars:
            pillar_name, pillar_score = weak_pillars[0]
            recommendations.append({
                "id": f"rec_pillar_{pillar_name.lower().replace(' ', '_')}",
                "title": f"Improve {pillar_name} pillar (currently {pillar_score:.1f}/100)",
                "priority": "medium",
                "description": f"{pillar_name} is your weakest pillar. Focus on addressing issues in this area for maximum impact.",
                "estimated_impact": f"High - Could improve overall DCS by {(100 - pillar_score) * 0.15:.1f} points",
                "module_link": "issues?pillar=" + pillar_name.lower().replace(" ", "_")
            })
        
        # ACS improvements
        acs_score = current_data.get("acs_score", 0)
        schema_coverage = current_data.get("schema_coverage", 0)
        
        if acs_score < 3.0:
            if schema_coverage < 0.5:
                recommendations.append({
                    "id": "rec_schema_coverage",
                    "title": f"Increase schema coverage (currently {schema_coverage * 100:.0f}%)",
                    "priority": "medium",
                    "description": "Adding structured data to more pages will improve AI readiness and search visibility.",
                    "estimated_impact": "Medium - Could improve ACS by 1-2 points",
                    "module_link": "schema-manager"
                })
            else:
                recommendations.append({
                    "id": "rec_llm_txt",
                    "title": "Generate and deploy LLM.txt file",
                    "priority": "low",
                    "description": "An LLM.txt file helps AI systems understand your site structure and content.",
                    "estimated_impact": "Low - Improves AI discoverability",
                    "module_link": "llm-txt-generator"
                })
        
        # Ensure we have at least 3 recommendations
        if len(recommendations) < 3:
            recommendations.append({
                "id": "rec_monitoring",
                "title": "Continue regular monitoring and optimization",
                "priority": "low",
                "description": "Maintain current SEO health by running regular scans and addressing new issues promptly.",
                "estimated_impact": "Low - Prevents regression",
                "module_link": "audit-dashboard"
            })
        
        return recommendations[:5]  # Top 5
    
    def _extract_evidence_citations(self, scan_result: ScanResult) -> List[Dict[str, Any]]:
        """Extract evidence citations from scan result."""
        citations = []
        
        # Extract from scores_json if available
        scores_json = scan_result.scores_json or {}
        
        # Add DCS catalog reference
        if scores_json.get("dcs", {}).get("catalog_version"):
            citations.append({
                "type": "catalog",
                "reference": f"DCS Catalog v{scores_json['dcs']['catalog_version']}",
                "description": "Scoring rules and weights",
                "badge": "catalog"
            })
        
        # Add pillar evidence
        pillars = scores_json.get("dcs", {}).get("pillars", [])
        for pillar in pillars[:3]:  # Top 3 pillars
            if pillar.get("top_issues"):
                citations.append({
                    "type": "pillar",
                    "reference": pillar.get("name", "Unknown"),
                    "description": f"{len(pillar.get('top_issues', []))} issues identified",
                    "badge": "pillar"
                })
        
        return citations[:5]  # Limit to 5 citations
    
    def _extract_key_findings(self, scan_data: Dict[str, Any]) -> List[str]:
        """Extract key findings from scan data."""
        findings = []
        
        dcs_score = scan_data.get("dcs_score", 0)
        critical_issues = scan_data.get("critical_issues", 0)
        
        # DCS score finding
        if dcs_score >= 80:
            findings.append("Site demonstrates strong SEO fundamentals")
        elif dcs_score < 50:
            findings.append("Site requires significant SEO improvements")
        
        # Critical issues finding
        if critical_issues > 10:
            findings.append(f"{critical_issues} critical issues require immediate attention")
        elif critical_issues > 0:
            findings.append(f"{critical_issues} critical issues identified")
        
        # Pillar findings
        pillars = scan_data.get("pillars", {})
        if pillars:
            strong_pillars = [name for name, score in pillars.items() if score >= 80]
            weak_pillars = [name for name, score in pillars.items() if score < 50]
            
            if strong_pillars:
                findings.append(f"Strong performance in {', '.join(strong_pillars[:2])}")
            if weak_pillars:
                findings.append(f"Improvement needed in {', '.join(weak_pillars[:2])}")
        
        return findings[:5]  # Top 5 findings
