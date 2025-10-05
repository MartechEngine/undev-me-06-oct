from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLAlchemyEnum, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum

class ReportTemplateCategory(str, enum.Enum):
    seo_performance = "seo_performance"
    site_audit = "site_audit"
    content_analysis = "content_analysis"
    competitor_research = "competitor_research"
    market_analysis = "market_analysis"
    social_media = "social_media"
    custom = "custom"

class ReportStatus(str, enum.Enum):
    draft = "draft"
    generating = "generating"
    completed = "completed"
    failed = "failed"
    scheduled = "scheduled"

class ReportFormat(str, enum.Enum):
    pdf = "pdf"
    html = "html"
    json = "json"
    csv = "csv"

class ScheduleFrequency(str, enum.Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    quarterly = "quarterly"

class ReportTemplate(Base):
    __tablename__ = "report_templates"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)  # Null for global templates
    name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(SQLAlchemyEnum(ReportTemplateCategory), nullable=False)
    
    # Template configuration
    template_config = Column(JSON, nullable=False)  # Template structure and sections
    default_parameters = Column(JSON)  # Default parameters for generation
    required_data_sources = Column(JSON)  # Required data sources (DCS, ACS, GSC, etc.)
    
    # Visual configuration
    cover_image_config = Column(JSON)  # Auto-generated cover image settings
    brand_settings = Column(JSON)  # Brand colors, fonts, logos
    layout_settings = Column(JSON)  # Page layout and styling
    
    # Template metadata
    is_global = Column(Boolean, default=False)  # Global vs project-specific
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)
    
    # Version control
    version = Column(String(20), default="1.0")
    parent_template_id = Column(Integer, ForeignKey("report_templates.id"))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    parent_template = relationship("ReportTemplate", remote_side=[id])
    child_templates = relationship("ReportTemplate", back_populates="parent_template")
    reports = relationship("Report", back_populates="template")
    schedules = relationship("ReportSchedule", back_populates="template")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("report_templates.id"), nullable=False)
    
    # Report identification
    name = Column(String(200), nullable=False)
    description = Column(Text)
    
    # Generation parameters
    date_range_start = Column(DateTime(timezone=True))
    date_range_end = Column(DateTime(timezone=True))
    parameters = Column(JSON)  # Custom parameters for this report
    
    # Status and progress
    status = Column(SQLAlchemyEnum(ReportStatus), default=ReportStatus.draft)
    progress_percentage = Column(Integer, default=0)
    error_message = Column(Text)
    
    # Output files
    output_formats = Column(JSON)  # List of generated formats
    file_paths = Column(JSON)  # Paths to generated files
    download_urls = Column(JSON)  # Signed URLs for downloads
    
    # Evidence and artifacts
    evidence_artifacts = Column(JSON)  # Attached evidence from Evidence Drawer
    blog_evidence_appendix = Column(JSON)  # Citations from AI Writer Studio
    
    # Metadata
    generation_time_seconds = Column(Float)
    file_size_bytes = Column(Integer)
    page_count = Column(Integer)
    
    # Access control
    is_stakeholder_version = Column(Boolean, default=False)  # Redacted costs version
    access_permissions = Column(JSON)  # Who can access this report
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True))

    project = relationship("Project")
    template = relationship("ReportTemplate", back_populates="reports")


class ReportSchedule(Base):
    __tablename__ = "report_schedules"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("report_templates.id"), nullable=False)
    
    # Schedule configuration
    name = Column(String(200), nullable=False)
    description = Column(Text)
    frequency = Column(SQLAlchemyEnum(ScheduleFrequency), nullable=False)
    
    # Timing configuration
    day_of_week = Column(Integer)  # 0-6 for weekly schedules
    day_of_month = Column(Integer)  # 1-31 for monthly schedules
    hour = Column(Integer, default=9)  # Hour to generate (0-23)
    minute = Column(Integer, default=0)  # Minute to generate (0-59)
    timezone = Column(String(50), default="UTC")
    
    # Generation parameters
    auto_date_range = Column(Boolean, default=True)  # Auto-calculate date range
    parameters = Column(JSON)  # Custom parameters for scheduled reports
    output_formats = Column(JSON)  # Desired output formats
    
    # Status and tracking
    is_active = Column(Boolean, default=True)
    last_run_at = Column(DateTime(timezone=True))
    next_run_at = Column(DateTime(timezone=True))
    run_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    
    # Output configuration
    generate_stakeholder_version = Column(Boolean, default=False)
    auto_cleanup_days = Column(Integer, default=90)  # Auto-delete old reports
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    template = relationship("ReportTemplate", back_populates="schedules")


class ReportSection(Base):
    __tablename__ = "report_sections"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    
    # Section identification
    section_key = Column(String(100), nullable=False)  # Unique key within report
    title = Column(String(200), nullable=False)
    description = Column(Text)
    
    # Section configuration
    section_type = Column(String(50), nullable=False)  # 'summary', 'chart', 'table', 'text', 'image'
    order_index = Column(Integer, default=0)
    
    # Content and data
    content_data = Column(JSON)  # Section-specific data
    chart_config = Column(JSON)  # Chart configuration if applicable
    table_data = Column(JSON)  # Table data if applicable
    
    # Visual settings
    styling = Column(JSON)  # Section-specific styling
    include_in_toc = Column(Boolean, default=True)  # Include in table of contents
    
    # Status
    is_generated = Column(Boolean, default=False)
    generation_error = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    report = relationship("Report")


class EvidenceArtifact(Base):
    __tablename__ = "evidence_artifacts"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    
    # Artifact identification
    name = Column(String(200), nullable=False)
    description = Column(Text)
    artifact_type = Column(String(50), nullable=False)  # 'screenshot', 'data_export', 'citation', 'document'
    
    # Source information
    source_type = Column(String(50))  # 'dcs_scan', 'acs_scan', 'gsc_data', 'ai_writer', 'manual'
    source_id = Column(String(100))  # ID of the source entity
    source_url = Column(String(500))  # Original URL if applicable
    
    # File information
    file_path = Column(String(500))
    file_size = Column(Integer)
    mime_type = Column(String(100))
    
    # Metadata and TTL
    metadata_json = Column(JSON)  # Additional metadata
    ttl_expires_at = Column(DateTime(timezone=True))  # TTL expiration
    is_expired = Column(Boolean, default=False)
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")


class ReportArtifactAssociation(Base):
    __tablename__ = "report_artifact_associations"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    artifact_id = Column(Integer, ForeignKey("evidence_artifacts.id"), nullable=False)
    
    # Association metadata
    section_key = Column(String(100))  # Which section uses this artifact
    usage_context = Column(String(200))  # How the artifact is used
    order_index = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    report = relationship("Report")
    artifact = relationship("EvidenceArtifact")


class ReportGenerationJob(Base):
    __tablename__ = "report_generation_jobs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    schedule_id = Column(Integer, ForeignKey("report_schedules.id"), nullable=True)
    
    # Job configuration
    job_type = Column(String(50), default="manual")  # 'manual', 'scheduled'
    parameters = Column(JSON)
    output_formats = Column(JSON)
    
    # Status and progress
    status = Column(SQLAlchemyEnum(ReportStatus), default=ReportStatus.generating)
    progress_percentage = Column(Integer, default=0)
    current_section = Column(String(100))
    error_message = Column(Text)
    
    # Performance metrics
    start_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True))
    generation_time_seconds = Column(Float)
    
    # Results
    generated_files = Column(JSON)  # List of generated file paths
    download_urls = Column(JSON)  # Signed download URLs
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    report = relationship("Report")
    schedule = relationship("ReportSchedule")





