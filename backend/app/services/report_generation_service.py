"""
Report Generation Service

Handles comprehensive report generation with DCS scoring, section assembly,
and export functionality with SSE progress updates.
"""
from typing import Dict, Any, List, Optional, Union
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import asyncio
import uuid
import yaml
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger
from app.models.project import Project
from app.models.scan_result import ScanResult
from app.core.sse_manager import sse_manager, SSEEventType
from app.services.dcs_scoring_service import DCScoringService
from app.services.rules_catalog import get_catalog
from app.schemas.common import AsyncTaskResponse, TaskStatusResponse

logger = get_logger(__name__)


class ReportSection:
    """Represents a report section with data and metadata."""
    
    def __init__(self, name: str, title: str, data: Dict[str, Any], template: str = "default"):
        self.name = name
        self.title = title
        self.data = data
        self.template = template
        self.generated_at = datetime.utcnow()


class ReportGenerationService:
    """Service for generating comprehensive SEO reports."""
    
    def __init__(self, db: Session):
        self.db = db
        self.dcs_service = DCScoringService(db)
        self._load_dcs_rules()
    
    def _load_dcs_rules(self):
        """Load DCS rules from configuration."""
        try:
            self.rules_catalog = get_catalog()
            self.dcs_rules = self.rules_catalog.raw()
            logger.info(f"Loaded DCS rules version {self.dcs_rules.get('version', 'unknown')}")
        except Exception as e:
            logger.error(f"Failed to load DCS rules: {e}")
            self.dcs_rules = {}
            self.rules_catalog = None
    
    async def generate_comprehensive_report(
        self,
        project_id: int,
        user_id: int,
        report_type: str = "comprehensive",
        sections: Optional[List[str]] = None,
        export_format: str = "pdf"
    ) -> AsyncTaskResponse:
        """
        Generate a comprehensive SEO report for a project.
        Returns task ID for async processing.
        """
        task_id = str(uuid.uuid4())
        
        # Default sections if not specified
        if sections is None:
            sections = [
                "executive_summary",
                "dcs_overview",
                "technical_audit",
                "content_analysis",
                "authority_metrics",
                "user_experience",
                "recommendations"
            ]
        
        # Start async report generation
        asyncio.create_task(self._generate_report_async(
            task_id, project_id, user_id, report_type, sections, export_format
        ))
        
        return AsyncTaskResponse(
            task_id=task_id,
            status="initiated",
            estimated_duration=300,  # 5 minutes estimate
            progress_url=f"/api/v1/reports/status/{task_id}",
            sse_channel=f"report_generation_{task_id}"
        )
    
    async def _generate_report_async(
        self,
        task_id: str,
        project_id: int,
        user_id: int,
        report_type: str,
        sections: List[str],
        export_format: str
    ):
        """Async report generation with progress updates."""
        try:
            # Emit start event
            await sse_manager.emit_event(
                user_id=user_id,
                event_type=SSEEventType.PROGRESS_UPDATE,
                data={
                    "task_id": task_id,
                    "status": "started",
                    "progress_percentage": 0,
                    "message": "Initializing report generation"
                }
            )
            
            project = self.db.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise ValueError(f"Project {project_id} not found")
            
            report_sections = []
            total_sections = len(sections)
            
            for i, section_name in enumerate(sections):
                # Update progress
                progress = int((i / total_sections) * 90)  # Reserve 10% for final assembly
                await sse_manager.emit_event(
                    user_id=user_id,
                    event_type=SSEEventType.PROGRESS_UPDATE,
                    data={
                        "task_id": task_id,
                        "status": "processing",
                        "progress_percentage": progress,
                        "message": f"Generating {section_name.replace('_', ' ').title()} section"
                    }
                )
                
                # Generate section
                section = await self._generate_section(project, section_name)
                if section:
                    report_sections.append(section)
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
            
            # Final assembly
            await sse_manager.emit_event(
                user_id=user_id,
                event_type=SSEEventType.PROGRESS_UPDATE,
                data={
                    "task_id": task_id,
                    "status": "finalizing",
                    "progress_percentage": 95,
                    "message": "Assembling final report"
                }
            )
            
            # Generate final report artifact
            report_artifact = await self._assemble_report(
                project, report_sections, export_format
            )
            
            # Complete
            await sse_manager.emit_event(
                user_id=user_id,
                event_type=SSEEventType.PROGRESS_UPDATE,
                data={
                    "task_id": task_id,
                    "status": "completed",
                    "progress_percentage": 100,
                    "message": "Report generation completed",
                    "result": {
                        "download_url": report_artifact.get("download_url"),
                        "file_size": report_artifact.get("file_size"),
                        "format": export_format
                    }
                }
            )
            
        except Exception as e:
            logger.error(f"Report generation failed for task {task_id}: {e}")
            await sse_manager.emit_event(
                user_id=user_id,
                event_type=SSEEventType.ERROR,
                data={
                    "task_id": task_id,
                    "status": "failed",
                    "error": str(e)
                }
            )
    
    async def _generate_section(self, project: Project, section_name: str) -> Optional[ReportSection]:
        """Generate a specific report section."""
        try:
            if section_name == "executive_summary":
                return await self._generate_executive_summary(project)
            elif section_name == "dcs_overview":
                return await self._generate_dcs_overview(project)
            elif section_name == "technical_audit":
                return await self._generate_technical_audit(project)
            elif section_name == "content_analysis":
                return await self._generate_content_analysis(project)
            elif section_name == "authority_metrics":
                return await self._generate_authority_metrics(project)
            elif section_name == "user_experience":
                return await self._generate_user_experience(project)
            elif section_name == "recommendations":
                return await self._generate_recommendations(project)
            else:
                logger.warning(f"Unknown section: {section_name}")
                return None
        except Exception as e:
            logger.error(f"Failed to generate section {section_name}: {e}")
            return None
    
    async def _generate_executive_summary(self, project: Project) -> ReportSection:
        """Generate executive summary section."""
        # Get latest DCS score
        dcs_score = await self.dcs_service.calculate_project_dcs(project.id)
        
        # Get key metrics
        latest_scan = self.db.query(ScanResult).filter(
            ScanResult.project_id == project.id
        ).order_by(ScanResult.created_at.desc()).first()
        
        data = {
            "project_name": project.name,
            "dcs_score": dcs_score.get("overall_score", 0),
            "scan_date": latest_scan.created_at if latest_scan else None,
            "key_findings": [
                f"Overall DCS Score: {dcs_score.get('overall_score', 0)}/100",
                f"Technical Health: {dcs_score.get('technical', {}).get('score', 0)}/100",
                f"Content Quality: {dcs_score.get('content', {}).get('score', 0)}/100",
                f"Authority Score: {dcs_score.get('authority', {}).get('score', 0)}/100"
            ],
            "recommendations_count": len(dcs_score.get("recommendations", []))
        }
        
        return ReportSection(
            name="executive_summary",
            title="Executive Summary",
            data=data,
            template="executive_summary"
        )
    
    async def _generate_dcs_overview(self, project: Project) -> ReportSection:
        """Generate DCS overview section using RuleCatalog."""
        dcs_score = await self.dcs_service.calculate_project_dcs(project.id)
        
        # Use RuleCatalog to get pillar information
        pillar_details = {}
        if self.rules_catalog:
            for pillar_name in ["technical", "content", "authority", "experience", "schema"]:
                pillar = self.rules_catalog.get_pillar(pillar_name)
                if pillar:
                    pillar_details[pillar_name] = {
                        "weight": pillar.get("weight", 0),
                        "description": pillar.get("description", ""),
                        "rules_count": len(pillar.get("rules", {}))
                    }
        
        data = {
            "overall_score": dcs_score.get("overall_score", 0),
            "pillar_scores": dcs_score.get("pillar_scores", {}),
            "pillar_details": pillar_details,
            "rule_breakdown": dcs_score.get("rule_breakdown", {}),
            "scoring_version": self.dcs_rules.get("scoring_version", "unknown"),
            "calculation_date": datetime.utcnow().isoformat()
        }
        
        return ReportSection(
            name="dcs_overview",
            title="Digital Content Score Overview",
            data=data,
            template="dcs_overview"
        )
    
    async def _generate_technical_audit(self, project: Project) -> ReportSection:
        """Generate technical audit section."""
        # Get technical scan results
        technical_results = self.db.query(ScanResult).filter(
            ScanResult.project_id == project.id,
            ScanResult.scan_type.in_(["technical", "performance", "crawl"])
        ).order_by(ScanResult.created_at.desc()).limit(10).all()
        
        data = {
            "performance_metrics": [],
            "crawl_issues": [],
            "technical_issues": [],
            "mobile_friendliness": {},
            "page_speed": {}
        }
        
        for result in technical_results:
            if result.scan_type == "performance":
                data["performance_metrics"].append(result.result_data)
            elif result.scan_type == "crawl":
                data["crawl_issues"].extend(result.result_data.get("issues", []))
        
        return ReportSection(
            name="technical_audit",
            title="Technical SEO Audit",
            data=data,
            template="technical_audit"
        )
    
    async def _generate_content_analysis(self, project: Project) -> ReportSection:
        """Generate content analysis section."""
        data = {
            "content_metrics": {},
            "keyword_analysis": {},
            "content_gaps": [],
            "optimization_opportunities": []
        }
        
        return ReportSection(
            name="content_analysis",
            title="Content Analysis",
            data=data,
            template="content_analysis"
        )
    
    async def _generate_authority_metrics(self, project: Project) -> ReportSection:
        """Generate authority metrics section."""
        data = {
            "backlink_profile": {},
            "domain_authority": {},
            "serp_positions": {},
            "competitor_comparison": {}
        }
        
        return ReportSection(
            name="authority_metrics",
            title="Authority & Rankings",
            data=data,
            template="authority_metrics"
        )
    
    async def _generate_user_experience(self, project: Project) -> ReportSection:
        """Generate user experience section."""
        data = {
            "core_web_vitals": {},
            "accessibility_score": {},
            "mobile_usability": {},
            "user_journey_analysis": {}
        }
        
        return ReportSection(
            name="user_experience",
            title="User Experience Analysis",
            data=data,
            template="user_experience"
        )
    
    async def _generate_recommendations(self, project: Project) -> ReportSection:
        """Generate recommendations section using RuleCatalog rules."""
        dcs_score = await self.dcs_service.calculate_project_dcs(project.id)
        
        # Generate rule-based recommendations
        rule_recommendations = []
        if self.rules_catalog:
            for pillar_name in ["technical", "content", "authority", "experience"]:
                pillar = self.rules_catalog.get_pillar(pillar_name)
                if pillar and pillar.get("rules"):
                    for rule_key, rule_data in pillar["rules"].items():
                        rule_recommendations.append({
                            "pillar": pillar_name,
                            "rule": rule_key,
                            "name": rule_data.get("name", rule_key),
                            "description": rule_data.get("description", ""),
                            "weight": rule_data.get("weight", 0),
                            "priority": "high" if rule_data.get("weight", 0) > 0.3 else "medium"
                        })
        
        data = {
            "priority_recommendations": dcs_score.get("recommendations", []),
            "rule_based_recommendations": rule_recommendations,
            "quick_wins": [],
            "long_term_strategy": [],
            "implementation_roadmap": {}
        }
        
        return ReportSection(
            name="recommendations",
            title="Recommendations & Action Plan",
            data=data,
            template="recommendations"
        )
    
    async def _assemble_report(
        self,
        project: Project,
        sections: List[ReportSection],
        export_format: str
    ) -> Dict[str, Any]:
        """Assemble final report artifact."""
        # For now, return a mock artifact
        # In production, this would generate PDF/HTML/etc.
        
        artifact = {
            "project_id": project.id,
            "project_name": project.name,
            "generated_at": datetime.utcnow().isoformat(),
            "format": export_format,
            "sections": [s.name for s in sections],
            "download_url": f"/api/v1/reports/download/{uuid.uuid4()}",
            "file_size": 1024 * 1024  # Mock 1MB file
        }
        
        return artifact
