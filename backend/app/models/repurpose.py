from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLAlchemyEnum, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum
import uuid

class RepurposingStatus(str, enum.Enum):
    pending = "pending"
    queued = "queued"
    analyzing = "analyzing"
    generating = "generating"
    optimizing = "optimizing"
    completed = "completed"
    failed = "failed"
    canceled = "canceled"

class ContentFormat(str, enum.Enum):
    # Social Media
    twitter_thread = "twitter_thread"
    twitter_post = "twitter_post"
    linkedin_post = "linkedin_post"
    linkedin_article = "linkedin_article"
    facebook_post = "facebook_post"
    instagram_caption = "instagram_caption"
    instagram_story = "instagram_story"
    tiktok_script = "tiktok_script"
    youtube_description = "youtube_description"
    
    # Blog & Articles
    blog_post = "blog_post"
    newsletter = "newsletter"
    press_release = "press_release"
    case_study = "case_study"
    whitepaper = "whitepaper"
    
    # Video & Audio
    video_script = "video_script"
    podcast_script = "podcast_script"
    webinar_outline = "webinar_outline"
    
    # Marketing Materials
    email_campaign = "email_campaign"
    ad_copy = "ad_copy"
    landing_page = "landing_page"
    product_description = "product_description"
    
    # Presentations
    slide_deck = "slide_deck"
    infographic_content = "infographic_content"
    
    # Other
    summary = "summary"
    bullet_points = "bullet_points"
    faq = "faq"
    custom = "custom"

class ContentTone(str, enum.Enum):
    professional = "professional"
    casual = "casual"
    friendly = "friendly"
    authoritative = "authoritative"
    conversational = "conversational"
    humorous = "humorous"
    inspirational = "inspirational"
    educational = "educational"
    persuasive = "persuasive"
    neutral = "neutral"

class ContentLength(str, enum.Enum):
    short = "short"        # < 100 words
    medium = "medium"      # 100-500 words
    long = "long"          # 500-1500 words
    extended = "extended"  # > 1500 words
    custom = "custom"      # User-defined

class ContentRepurposingJob(Base):
    __tablename__ = "content_repurposing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(36), unique=True, nullable=False, index=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Source Content
    name = Column(String(255), nullable=False)
    original_content_draft_id = Column(Integer, ForeignKey("content_drafts.id"), nullable=True)
    source_url = Column(String(2048), nullable=True)
    source_text = Column(Text, nullable=True)
    source_title = Column(String(500), nullable=True)
    source_metadata = Column(JSON, default=dict)
    
    # Target Configuration
    target_format = Column(SQLAlchemyEnum(ContentFormat), nullable=False)
    target_tone = Column(SQLAlchemyEnum(ContentTone), default=ContentTone.professional)
    target_length = Column(SQLAlchemyEnum(ContentLength), default=ContentLength.medium)
    target_audience = Column(String(255), nullable=True)
    custom_instructions = Column(Text, nullable=True)
    
    # Processing Status
    status = Column(SQLAlchemyEnum(RepurposingStatus), default=RepurposingStatus.pending, nullable=False, index=True)
    progress_percentage = Column(Float, default=0.0)
    current_stage = Column(String(100))
    error_message = Column(Text)
    
    # Output Configuration
    generate_multiple_variants = Column(Boolean, default=False)
    variant_count = Column(Integer, default=1)
    include_hashtags = Column(Boolean, default=True)
    include_cta = Column(Boolean, default=True)
    preserve_key_points = Column(Boolean, default=True)
    
    # Results
    repurposed_content = Column(JSON, default=dict)  # Main generated content
    content_variants = Column(JSON, default=list)    # Alternative versions
    content_analysis = Column(JSON, default=dict)    # Analysis of source content
    optimization_suggestions = Column(JSON, default=list)  # AI suggestions
    
    # Quality Metrics
    readability_score = Column(Float)
    engagement_score = Column(Float)
    seo_score = Column(Float)
    brand_alignment_score = Column(Float)
    
    # AI Processing
    ai_model_used = Column(String(100))
    ai_confidence = Column(Float)
    ai_processing_time = Column(Float)
    
    # Credits and Costs
    estimated_credits = Column(Integer)
    actual_credits_used = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    project = relationship("Project")
    original_draft = relationship("ContentDraft")
    created_by = relationship("User")
    outputs = relationship("ContentRepurposeOutput", back_populates="job", cascade="all, delete-orphan")


class ContentRepurposeOutput(Base):
    __tablename__ = "content_repurpose_outputs"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("content_repurposing_jobs.id"), nullable=False, index=True)
    
    # Output Details
    variant_name = Column(String(255), nullable=False)  # e.g., "Version A", "Casual Tone"
    content_format = Column(SQLAlchemyEnum(ContentFormat), nullable=False)
    generated_content = Column(Text, nullable=False)
    
    # Content Structure
    title = Column(String(500))
    subtitle = Column(String(500))
    main_content = Column(Text)
    call_to_action = Column(String(500))
    hashtags = Column(JSON, default=list)
    mentions = Column(JSON, default=list)
    
    # Format-Specific Data
    format_specific_data = Column(JSON, default=dict)  # Platform-specific formatting
    
    # Quality Metrics
    word_count = Column(Integer)
    character_count = Column(Integer)
    reading_time_minutes = Column(Float)
    
    # Performance Predictions
    predicted_engagement = Column(Float)
    predicted_reach = Column(Float)
    virality_score = Column(Float)
    
    # Optimization
    seo_keywords = Column(JSON, default=list)
    optimization_notes = Column(Text)
    
    # Metadata
    generation_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    # Relationships
    job = relationship("ContentRepurposingJob", back_populates="outputs")


class RepurposeTemplate(Base):
    __tablename__ = "repurpose_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Template Details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    content_format = Column(SQLAlchemyEnum(ContentFormat), nullable=False)
    
    # Template Configuration
    template_content = Column(Text, nullable=False)  # Template with placeholders
    tone = Column(SQLAlchemyEnum(ContentTone), default=ContentTone.professional)
    length = Column(SQLAlchemyEnum(ContentLength), default=ContentLength.medium)
    
    # Template Variables
    required_variables = Column(JSON, default=list)  # List of required placeholders
    optional_variables = Column(JSON, default=list)  # List of optional placeholders
    
    # Usage and Performance
    usage_count = Column(Integer, default=0)
    avg_performance_score = Column(Float)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=False)  # Can be shared across projects
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project")
    created_by = relationship("User")





