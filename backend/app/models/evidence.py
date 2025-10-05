from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, ForeignKey, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum

from app.db.base import Base

class EvidenceType(str, Enum):
    screenshot = "screenshot"
    document = "document"
    video = "video"
    audio = "audio"
    data_export = "data_export"
    api_response = "api_response"
    email = "email"
    social_post = "social_post"
    advertisement = "advertisement"
    webpage = "webpage"
    analytics_report = "analytics_report"
    competitor_analysis = "competitor_analysis"
    survey_response = "survey_response"
    user_feedback = "user_feedback"
    other = "other"

class EvidenceStatus(str, Enum):
    draft = "draft"
    pending_review = "pending_review"
    approved = "approved"
    rejected = "rejected"
    archived = "archived"

class EvidenceSource(str, Enum):
    manual_upload = "manual_upload"
    automated_capture = "automated_capture"
    api_integration = "api_integration"
    web_scraping = "web_scraping"
    email_import = "email_import"
    social_monitoring = "social_monitoring"
    analytics_export = "analytics_export"
    survey_platform = "survey_platform"
    crm_system = "crm_system"
    other = "other"

class EvidenceItem(Base):
    """
    Evidence items that can be attached to reports, campaigns, or projects.
    Supports various types of evidence with metadata and approval workflows.
    """
    __tablename__ = "evidence_items"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    
    # Basic Information
    name = Column(String(200), nullable=False)
    description = Column(Text)
    type = Column(SQLAlchemyEnum(EvidenceType), nullable=False, index=True)
    source = Column(SQLAlchemyEnum(EvidenceSource), nullable=False)
    
    # File Information
    file_path = Column(String(500))
    file_name = Column(String(200))
    file_size = Column(Integer)
    mime_type = Column(String(100))
    file_hash = Column(String(64))  # SHA-256 hash for integrity
    
    # Content and Metadata
    content_text = Column(Text)  # Extracted text content
    metadata_json = Column(JSON)  # Flexible metadata storage
    tags = Column(JSON)  # Array of tags for categorization
    
    # Capture Information
    captured_at = Column(DateTime(timezone=True))
    capture_url = Column(String(1000))  # Original URL if applicable
    capture_method = Column(String(100))
    capture_settings = Column(JSON)
    
    # Approval Workflow
    status = Column(SQLAlchemyEnum(EvidenceStatus), default=EvidenceStatus.draft, nullable=False, index=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"))
    reviewed_at = Column(DateTime(timezone=True))
    review_notes = Column(Text)
    
    # Organization
    folder_path = Column(String(500))  # Virtual folder structure
    is_favorite = Column(Boolean, default=False)
    is_confidential = Column(Boolean, default=False)
    
    # Usage Tracking
    usage_count = Column(Integer, default=0)
    last_used_at = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project")
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    annotations = relationship("EvidenceAnnotation", back_populates="evidence_item")

class EvidenceAnnotation(Base):
    """
    Annotations and comments on evidence items for collaborative review.
    """
    __tablename__ = "evidence_annotations"

    id = Column(Integer, primary_key=True, index=True)
    evidence_item_id = Column(Integer, ForeignKey("evidence_items.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Annotation Content
    annotation_text = Column(Text, nullable=False)
    annotation_type = Column(String(50), default="comment")  # comment, highlight, note, etc.
    
    # Position Information (for visual annotations)
    position_data = Column(JSON)  # Coordinates, timestamps, etc.
    
    # Threading
    parent_annotation_id = Column(Integer, ForeignKey("evidence_annotations.id"))
    is_resolved = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    evidence_item = relationship("EvidenceItem", back_populates="annotations")
    user = relationship("User")
    parent_annotation = relationship("EvidenceAnnotation", remote_side=[id], back_populates="replies")
    replies = relationship(
        "EvidenceAnnotation",
        remote_side=[parent_annotation_id],
        back_populates="parent_annotation",
        overlaps="parent_annotation",
    )

class EvidenceCollection(Base):
    """
    Collections of evidence items for organizing related evidence.
    """
    __tablename__ = "evidence_collections"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    
    # Collection Information
    name = Column(String(200), nullable=False)
    description = Column(Text)
    color = Column(String(7))  # Hex color code
    icon = Column(String(50))
    
    # Organization
    is_public = Column(Boolean, default=False)
    is_template = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project")
    items = relationship("EvidenceCollectionItem", back_populates="collection")

class EvidenceCollectionItem(Base):
    """
    Association table for evidence items in collections.
    """
    __tablename__ = "evidence_collection_items"

    id = Column(Integer, primary_key=True, index=True)
    collection_id = Column(Integer, ForeignKey("evidence_collections.id"), nullable=False, index=True)
    evidence_item_id = Column(Integer, ForeignKey("evidence_items.id"), nullable=False, index=True)
    
    # Organization within collection
    sort_order = Column(Integer, default=0)
    notes = Column(Text)
    
    # Timestamps
    added_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    collection = relationship("EvidenceCollection", back_populates="items")
    evidence_item = relationship("EvidenceItem")

class EvidenceTemplate(Base):
    """
    Templates for evidence capture with predefined settings and workflows.
    """
    __tablename__ = "evidence_templates"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)  # Null for global templates
    
    # Template Information
    name = Column(String(200), nullable=False)
    description = Column(Text)
    evidence_type = Column(SQLAlchemyEnum(EvidenceType), nullable=False)
    
    # Template Configuration
    capture_settings = Column(JSON)  # Default capture settings
    metadata_schema = Column(JSON)  # Required/optional metadata fields
    approval_workflow = Column(JSON)  # Approval steps and rules
    
    # Organization
    is_global = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    category = Column(String(100))
    
    # Usage Tracking
    usage_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project")





