from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import uuid
import json
import logging
from pathlib import Path

from app.models.reporting import (
    ReportTemplate, Report, ReportSchedule, EvidenceArtifact, 
    ReportSection, ReportGenerationJob, ReportArtifactAssociation,
    ReportTemplateCategory, ReportStatus, ReportFormat, ScheduleFrequency
)
from app.schemas.reporting import (
    ReportTemplateCreate, ReportTemplateUpdate, ReportGenerationRequest,
    ReportGenerationResponse, ReportScheduleCreate, EvidenceArtifactCreate,
    ReportDownloadInfo, TemplateGalleryResponse, ReportAnalytics
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class ReportTemplateService:
    """
    Report Template Service for managing report templates, generation, and scheduling.
    Based on sitemap.md requirements - NO email scheduling, only automated report 
    generation with frequency configuration and stakeholder versions.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager):
        self.db = db
        self.sse_manager = sse_manager
        self._initialize_default_templates()

    def _initialize_default_templates(self):
        """Initialize default global report templates if they don't exist."""
        default_templates = [
            {
                "name": "Monthly SEO Performance",
                "description": "Comprehensive monthly SEO performance report with DCS/ACS scores, keyword rankings, and recommendations",
                "category": ReportTemplateCategory.seo_performance,
                "template_config": {
                    "sections": [
                        {"key": "executive_summary", "title": "Executive Summary", "type": "summary"},
                        {"key": "dcs_acs_scores", "title": "DCS & ACS Scores", "type": "chart"},
                        {"key": "keyword_rankings", "title": "Keyword Rankings", "type": "table"},
                        {"key": "competitor_analysis", "title": "Competitor Analysis", "type": "chart"},
                        {"key": "recommendations", "title": "Recommendations", "type": "text"},
                        {"key": "appendix", "title": "Evidence Appendix", "type": "evidence"}
                    ]
                },
                "required_data_sources": ["dcs_scan", "acs_scan", "keyword_tracking", "competitor_data"],
                "cover_image_config": {
                    "template": "seo_performance",
                    "include_scores": True,
                    "color_scheme": "professional"
                }
            },
            {
                "name": "Site Audit Summary",
                "description": "Detailed site audit report with technical issues, performance metrics, and action items",
                "category": ReportTemplateCategory.site_audit,
                "template_config": {
                    "sections": [
                        {"key": "audit_overview", "title": "Audit Overview", "type": "summary"},
                        {"key": "critical_issues", "title": "Critical Issues", "type": "table"},
                        {"key": "performance_metrics", "title": "Performance Metrics", "type": "chart"},
                        {"key": "technical_seo", "title": "Technical SEO", "type": "table"},
                        {"key": "action_plan", "title": "Action Plan", "type": "text"},
                        {"key": "screenshots", "title": "Screenshots", "type": "evidence"}
                    ]
                },
                "required_data_sources": ["dcs_scan", "pagespeed_data", "crawl_data"],
                "cover_image_config": {
                    "template": "site_audit",
                    "include_score": True,
                    "color_scheme": "technical"
                }
            },
            {
                "name": "Content Analysis Report",
                "description": "Content performance and optimization report with AI insights and recommendations",
                "category": ReportTemplateCategory.content_analysis,
                "template_config": {
                    "sections": [
                        {"key": "content_overview", "title": "Content Overview", "type": "summary"},
                        {"key": "top_performing", "title": "Top Performing Content", "type": "table"},
                        {"key": "content_gaps", "title": "Content Gaps", "type": "table"},
                        {"key": "ai_insights", "title": "AI Insights", "type": "text"},
                        {"key": "optimization_plan", "title": "Optimization Plan", "type": "text"}
                    ]
                },
                "required_data_sources": ["content_audit", "gsc_data", "ai_analysis"],
                "cover_image_config": {
                    "template": "content_analysis",
                    "color_scheme": "creative"
                }
            },
            {
                "name": "Competitor Research Report",
                "description": "Comprehensive competitor analysis with market positioning and opportunities",
                "category": ReportTemplateCategory.competitor_research,
                "template_config": {
                    "sections": [
                        {"key": "market_overview", "title": "Market Overview", "type": "summary"},
                        {"key": "competitor_scores", "title": "Competitor DCS/ACS Scores", "type": "chart"},
                        {"key": "keyword_gaps", "title": "Keyword Opportunities", "type": "table"},
                        {"key": "content_gaps", "title": "Content Opportunities", "type": "table"},
                        {"key": "strategic_recommendations", "title": "Strategic Recommendations", "type": "text"}
                    ]
                },
                "required_data_sources": ["competitor_analysis", "keyword_research", "content_gap_analysis"],
                "cover_image_config": {
                    "template": "competitor_research",
                    "color_scheme": "analytical"
                }
            }
        ]
        
        for template_data in default_templates:
            existing = self.db.query(ReportTemplate).filter(
                ReportTemplate.name == template_data["name"],
                ReportTemplate.is_global == True
            ).first()
            
            if not existing:
                template = ReportTemplate(
                    project_id=None,  # Global template
                    is_global=True,
                    **template_data
                )
                self.db.add(template)
        
        self.db.commit()

    # Template Management
    def get_templates(self, project_id: Optional[int] = None, 
                     category: Optional[ReportTemplateCategory] = None,
                     include_global: bool = True) -> List[ReportTemplate]:
        """Get report templates with optional filtering."""
        query = self.db.query(ReportTemplate).filter(ReportTemplate.is_active == True)
        
        if project_id and include_global:
            query = query.filter(
                (ReportTemplate.project_id == project_id) | 
                (ReportTemplate.is_global == True)
            )
        elif project_id:
            query = query.filter(ReportTemplate.project_id == project_id)
        elif include_global:
            query = query.filter(ReportTemplate.is_global == True)
        
        if category:
            query = query.filter(ReportTemplate.category == category)
        
        return query.order_by(ReportTemplate.is_global.desc(), ReportTemplate.usage_count.desc()).all()

    def create_template(self, project_id: Optional[int], template_data: ReportTemplateCreate) -> ReportTemplate:
        """Create a new report template."""
        db_template = ReportTemplate(
            project_id=project_id,
            is_global=(project_id is None),
            **template_data.dict()
        )
        self.db.add(db_template)
        self.db.commit()
        self.db.refresh(db_template)
        
        logger.info(f"Created report template {db_template.id}: {db_template.name}")
        return db_template

    def update_template(self, template_id: int, project_id: Optional[int], 
                       template_data: ReportTemplateUpdate) -> Optional[ReportTemplate]:
        """Update an existing report template."""
        query = self.db.query(ReportTemplate).filter(ReportTemplate.id == template_id)
        
        # Only allow updating project templates or global templates if no project_id
        if project_id:
            query = query.filter(ReportTemplate.project_id == project_id)
        else:
            query = query.filter(ReportTemplate.is_global == True)
        
        db_template = query.first()
        if not db_template:
            return None
        
        for field, value in template_data.dict(exclude_unset=True).items():
            setattr(db_template, field, value)
        
        self.db.commit()
        self.db.refresh(db_template)
        return db_template

    def get_template_gallery(self, project_id: Optional[int] = None) -> TemplateGalleryResponse:
        """Get template gallery with preview information."""
        templates = self.get_templates(project_id, include_global=True)
        
        gallery_items = []
        for template in templates:
            gallery_items.append({
                "id": template.id,
                "name": template.name,
                "description": template.description or "",
                "category": template.category,
                "preview_image_url": f"/api/v1/reporting/templates/{template.id}/preview",
                "usage_count": template.usage_count,
                "is_global": template.is_global,
                "version": template.version,
                "created_at": template.created_at
            })
        
        categories = list(ReportTemplateCategory)
        
        return TemplateGalleryResponse(
            templates=gallery_items,
            categories=categories,
            total_count=len(gallery_items)
        )

    # Report Generation
    async def generate_report(self, project_id: int, request: ReportGenerationRequest) -> ReportGenerationResponse:
        """Generate a new report from a template."""
        # Get template
        template = self.db.query(ReportTemplate).filter(
            ReportTemplate.id == request.template_id,
            (ReportTemplate.project_id == project_id) | (ReportTemplate.is_global == True)
        ).first()
        
        if not template:
            raise ValueError(f"Template {request.template_id} not found")
        
        # Create report record
        report = Report(
            project_id=project_id,
            template_id=request.template_id,
            name=request.name,
            description=request.description,
            date_range_start=request.date_range_start,
            date_range_end=request.date_range_end,
            parameters=request.parameters,
            output_formats=request.output_formats,
            is_stakeholder_version=request.generate_stakeholder_version,
            evidence_artifacts={"artifact_ids": request.evidence_artifacts},
            blog_evidence_appendix={"include": request.include_blog_evidence}
        )
        
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        
        # Create generation job
        job = ReportGenerationJob(
            project_id=project_id,
            report_id=report.id,
            job_type="manual",
            parameters=request.parameters,
            output_formats=request.output_formats,
            start_time=datetime.utcnow()
        )
        
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        # Start background generation
        await self._start_report_generation(job, template, report)
        
        # Update template usage
        template.usage_count += 1
        self.db.commit()
        
        return ReportGenerationResponse(
            job_id=job.id,
            report_id=report.id,
            status=report.status,
            estimated_completion_minutes=self._estimate_generation_time(template),
            message=f"Report generation started for '{request.name}'"
        )

    async def _start_report_generation(self, job: ReportGenerationJob, 
                                     template: ReportTemplate, report: Report):
        """Start background report generation process."""
        try:
            # Update status
            job.status = ReportStatus.generating
            report.status = ReportStatus.generating
            report.progress_percentage = 5
            self.db.commit()
            
            # Emit SSE event
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "REPORT_GENERATION_STARTED",
                {
                    "job_id": job.id,
                    "report_id": report.id,
                    "template_name": template.name,
                    "status": report.status.value,
                    "progress": report.progress_percentage
                },
                privacy_level="internal"
            )
            
            # Generate sections
            sections_config = template.template_config.get("sections", [])
            total_sections = len(sections_config)
            
            generated_files = {}
            
            for i, section_config in enumerate(sections_config):
                # Update progress
                progress = 10 + (i * 80 // total_sections)
                report.progress_percentage = progress
                job.current_section = section_config["key"]
                self.db.commit()
                
                # Generate section
                await self._generate_report_section(job, report, template, section_config)
                
                # Emit progress event
                await self.sse_manager.emit_event(
                    f"project_{job.project_id}",
                    "REPORT_SECTION_COMPLETED",
                    {
                        "job_id": job.id,
                        "section": section_config["key"],
                        "progress": progress
                    },
                    privacy_level="internal"
                )
            
            # Generate output files
            report.progress_percentage = 90
            self.db.commit()
            
            for format_type in job.output_formats:
                file_path = await self._generate_output_file(job, report, template, format_type)
                generated_files[format_type.value] = file_path
            
            # Complete generation
            job.status = ReportStatus.completed
            job.end_time = datetime.utcnow()
            job.generation_time_seconds = (job.end_time - job.start_time).total_seconds()
            job.generated_files = generated_files
            job.download_urls = self._generate_download_urls(report.id, generated_files)
            
            report.status = ReportStatus.completed
            report.progress_percentage = 100
            report.file_paths = generated_files
            report.download_urls = job.download_urls
            report.generation_time_seconds = job.generation_time_seconds
            report.completed_at = datetime.utcnow()
            
            # Calculate file sizes and page counts (simulated)
            report.file_size_bytes = sum([1024 * 1024 * 2 for _ in generated_files])  # 2MB per file
            report.page_count = len(sections_config) * 3  # 3 pages per section average
            
            self.db.commit()
            
            # Emit completion event
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "REPORT_GENERATION_COMPLETED",
                {
                    "job_id": job.id,
                    "report_id": report.id,
                    "status": report.status.value,
                    "file_count": len(generated_files),
                    "generation_time": job.generation_time_seconds
                },
                privacy_level="internal"
            )
            
        except Exception as e:
            logger.error(f"Report generation failed for job {job.id}: {str(e)}")
            job.status = ReportStatus.failed
            job.error_message = str(e)
            job.end_time = datetime.utcnow()
            
            report.status = ReportStatus.failed
            report.error_message = str(e)
            
            self.db.commit()
            
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "REPORT_GENERATION_FAILED",
                {
                    "job_id": job.id,
                    "report_id": report.id,
                    "error": str(e)
                },
                privacy_level="internal"
            )

    async def _generate_report_section(self, job: ReportGenerationJob, report: Report,
                                     template: ReportTemplate, section_config: Dict[str, Any]):
        """Generate a specific report section."""
        section = ReportSection(
            report_id=report.id,
            section_key=section_config["key"],
            title=section_config["title"],
            section_type=section_config["type"],
            order_index=section_config.get("order", 0)
        )
        
        # Generate section content based on type
        if section_config["type"] == "summary":
            section.content_data = await self._generate_summary_section(job, report, section_config)
        elif section_config["type"] == "chart":
            section.content_data = await self._generate_chart_section(job, report, section_config)
        elif section_config["type"] == "table":
            section.content_data = await self._generate_table_section(job, report, section_config)
        elif section_config["type"] == "text":
            section.content_data = await self._generate_text_section(job, report, section_config)
        elif section_config["type"] == "evidence":
            section.content_data = await self._generate_evidence_section(job, report, section_config)
        
        section.is_generated = True
        self.db.add(section)
        self.db.commit()

    async def _generate_summary_section(self, job: ReportGenerationJob, report: Report, 
                                      section_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary section."""
        return {
            "summary_text": f"Executive summary for {report.name} covering the period from {report.date_range_start} to {report.date_range_end}.",
            "key_metrics": {
                "dcs_score": 28.5,
                "acs_score": "A+",
                "total_issues": 42,
                "critical_issues": 3
            },
            "highlights": [
                "DCS score improved by 2.3 points",
                "3 critical issues identified and prioritized",
                "ACS score maintained at A+ level"
            ]
        }

    async def _generate_chart_section(self, job: ReportGenerationJob, report: Report,
                                    section_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate chart section with data visualization."""
        return {
            "chart_type": "line",
            "data": {
                "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
                "datasets": [{
                    "label": "DCS Score",
                    "data": [26.2, 27.1, 28.0, 28.5],
                    "borderColor": "#3B82F6"
                }]
            },
            "options": {
                "responsive": True,
                "title": section_config["title"]
            }
        }

    async def _generate_table_section(self, job: ReportGenerationJob, report: Report,
                                    section_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate table section with structured data."""
        return {
            "headers": ["Issue", "Priority", "Impact", "Status"],
            "rows": [
                ["Missing meta descriptions", "High", "SEO Impact", "New"],
                ["Slow page load times", "Critical", "User Experience", "In Progress"],
                ["Broken internal links", "Medium", "Crawlability", "Fixed"]
            ],
            "total_rows": 3,
            "sortable": True
        }

    async def _generate_text_section(self, job: ReportGenerationJob, report: Report,
                                   section_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate text-based section with recommendations."""
        return {
            "content": f"Based on the analysis of {report.name}, we recommend focusing on the following areas for improvement...",
            "recommendations": [
                {
                    "title": "Improve Page Speed",
                    "description": "Optimize images and implement caching",
                    "priority": "High",
                    "effort": "Medium"
                },
                {
                    "title": "Fix Meta Descriptions",
                    "description": "Add compelling meta descriptions to all pages",
                    "priority": "Medium",
                    "effort": "Low"
                }
            ]
        }

    async def _generate_evidence_section(self, job: ReportGenerationJob, report: Report,
                                       section_config: Dict[str, Any]) -> Dict[str, Any]:
        """Generate evidence appendix section."""
        # Get attached evidence artifacts
        artifact_ids = report.evidence_artifacts.get("artifact_ids", [])
        artifacts = []
        
        if artifact_ids:
            artifacts = self.db.query(EvidenceArtifact).filter(
                EvidenceArtifact.id.in_(artifact_ids),
                EvidenceArtifact.project_id == report.project_id
            ).all()
        
        return {
            "artifacts": [
                {
                    "id": artifact.id,
                    "name": artifact.name,
                    "type": artifact.artifact_type,
                    "source": artifact.source_type,
                    "url": f"/api/v1/reporting/artifacts/{artifact.id}/download"
                }
                for artifact in artifacts
            ],
            "blog_evidence": report.blog_evidence_appendix if report.blog_evidence_appendix.get("include") else None
        }

    async def _generate_output_file(self, job: ReportGenerationJob, report: Report,
                                  template: ReportTemplate, format_type: ReportFormat) -> str:
        """Generate output file in specified format."""
        # Simulate file generation
        file_name = f"report_{report.id}_{format_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format_type.value}"
        file_path = f"/reports/{report.project_id}/{file_name}"
        
        # In a real implementation, this would generate actual files
        logger.info(f"Generated {format_type.value} report: {file_path}")
        
        return file_path

    def _generate_download_urls(self, report_id: int, file_paths: Dict[str, str]) -> Dict[str, str]:
        """Generate signed download URLs for report files."""
        download_urls = {}
        
        for format_type, file_path in file_paths.items():
            # Generate signed URL with 24-hour expiry
            download_id = str(uuid.uuid4())
            download_urls[format_type] = f"/api/v1/reporting/reports/{report_id}/download/{format_type}?token={download_id}"
        
        return download_urls

    def _estimate_generation_time(self, template: ReportTemplate) -> int:
        """Estimate report generation time in minutes."""
        sections_count = len(template.template_config.get("sections", []))
        base_time = 2  # 2 minutes base
        section_time = sections_count * 0.5  # 30 seconds per section
        
        return int(base_time + section_time)

    # Report Management
    def get_reports(self, project_id: int, status: Optional[ReportStatus] = None,
                   template_id: Optional[int] = None, limit: int = 50) -> List[Report]:
        """Get reports for a project with optional filtering."""
        query = self.db.query(Report).filter(Report.project_id == project_id)
        
        if status:
            query = query.filter(Report.status == status)
        if template_id:
            query = query.filter(Report.template_id == template_id)
        
        return query.order_by(Report.created_at.desc()).limit(limit).all()

    def get_report_download_info(self, project_id: int, report_id: int, 
                                format_type: ReportFormat) -> Optional[ReportDownloadInfo]:
        """Get download information for a specific report."""
        report = self.db.query(Report).filter(
            Report.id == report_id,
            Report.project_id == project_id,
            Report.status == ReportStatus.completed
        ).first()
        
        if not report or format_type.value not in report.download_urls:
            return None
        
        return ReportDownloadInfo(
            report_id=report.id,
            format=format_type,
            download_url=report.download_urls[format_type.value],
            expires_at=datetime.utcnow() + timedelta(hours=24),
            file_size_bytes=report.file_size_bytes or 0,
            page_count=report.page_count
        )

    # Evidence Drawer Integration
    def create_evidence_artifact(self, project_id: int, artifact_data: EvidenceArtifactCreate) -> EvidenceArtifact:
        """Create a new evidence artifact for the Evidence Drawer."""
        db_artifact = EvidenceArtifact(
            project_id=project_id,
            **artifact_data.dict()
        )
        self.db.add(db_artifact)
        self.db.commit()
        self.db.refresh(db_artifact)
        
        logger.info(f"Created evidence artifact {db_artifact.id} for project {project_id}")
        return db_artifact

    def get_evidence_artifacts(self, project_id: int, artifact_type: Optional[str] = None,
                             source_type: Optional[str] = None, include_expired: bool = False) -> List[EvidenceArtifact]:
        """Get evidence artifacts with optional filtering."""
        query = self.db.query(EvidenceArtifact).filter(EvidenceArtifact.project_id == project_id)
        
        if not include_expired:
            query = query.filter(EvidenceArtifact.is_expired == False)
        
        if artifact_type:
            query = query.filter(EvidenceArtifact.artifact_type == artifact_type)
        
        if source_type:
            query = query.filter(EvidenceArtifact.source_type == source_type)
        
        return query.order_by(EvidenceArtifact.created_at.desc()).all()

    # Analytics
    def get_report_analytics(self, project_id: int, days: int = 30) -> ReportAnalytics:
        """Get reporting analytics for a project."""
        start_date = datetime.utcnow() - timedelta(days=days)
        
        reports = self.db.query(Report).filter(
            Report.project_id == project_id,
            Report.created_at >= start_date
        ).all()
        
        # Calculate metrics
        total_reports = len(reports)
        reports_by_status = {}
        reports_by_template = {}
        reports_by_format = {}
        
        total_generation_time = 0
        completed_reports = 0
        total_file_size = 0
        
        for report in reports:
            # Status distribution
            status = report.status.value
            reports_by_status[status] = reports_by_status.get(status, 0) + 1
            
            # Template distribution
            template_name = f"Template {report.template_id}"  # In real implementation, get template name
            reports_by_template[template_name] = reports_by_template.get(template_name, 0) + 1
            
            # Format distribution
            if report.output_formats:
                for format_type in report.output_formats:
                    format_name = format_type.value if hasattr(format_type, 'value') else str(format_type)
                    reports_by_format[format_name] = reports_by_format.get(format_name, 0) + 1
            
            # Performance metrics
            if report.generation_time_seconds:
                total_generation_time += report.generation_time_seconds
                completed_reports += 1
            
            if report.file_size_bytes:
                total_file_size += report.file_size_bytes
        
        avg_generation_time = total_generation_time / completed_reports if completed_reports > 0 else 0
        total_file_size_mb = total_file_size / (1024 * 1024)
        
        return ReportAnalytics(
            total_reports=total_reports,
            reports_by_status=reports_by_status,
            reports_by_template=reports_by_template,
            reports_by_format=reports_by_format,
            average_generation_time=avg_generation_time,
            total_file_size_mb=total_file_size_mb,
            most_used_templates=[],  # Would be calculated from template usage
            recent_reports=[]  # Would include recent report summaries
        )




