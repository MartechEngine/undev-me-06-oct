from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum as SQLAlchemyEnum, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base
import enum

class SocialPostStatus(str, enum.Enum):
    planned = "planned"
    draft = "draft"
    approved = "approved"
    scheduled = "scheduled"
    published = "published"
    failed = "failed"
    archived = "archived"

class SocialPlatform(str, enum.Enum):
    facebook = "facebook"
    instagram = "instagram"
    twitter = "twitter"
    linkedin = "linkedin"
    tiktok = "tiktok"
    youtube = "youtube"
    pinterest = "pinterest"

class ContentType(str, enum.Enum):
    text_post = "text_post"
    image_post = "image_post"
    video_post = "video_post"
    carousel = "carousel"
    story = "story"
    reel = "reel"
    thread = "thread"
    poll = "poll"

class CreativePresetCategory(str, enum.Enum):
    social_media = "social_media"
    advertising = "advertising"
    branding = "branding"
    promotional = "promotional"
    educational = "educational"
    seasonal = "seasonal"


class AssetType(str, enum.Enum):
    image = "image"
    video = "video"
    gif = "gif"
    document = "document"
    audio = "audio"

class ExportFormat(str, enum.Enum):
    original = "original"
    square_1x1 = "square_1x1"
    landscape_16x9 = "landscape_16x9"
    portrait_9x16 = "portrait_9x16"
    story_9x16 = "story_9x16"
    cover_16x9 = "cover_16x9"

class GenerationStatus(str, enum.Enum):
    pending = "pending"
    generating = "generating"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"

class SocialCampaign(Base):
    __tablename__ = "social_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    theme = Column(Text)
    brand_voice = Column(Text)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    target_platforms = Column(JSON, nullable=False) # e.g., ["facebook", "twitter"]
    posting_frequency = Column(String(50)) # e.g., "daily", "weekly"
    content_types = Column(JSON) # e.g., ["image_post", "video_short"]
    
    # Enhanced campaign features
    campaign_goals = Column(JSON) # e.g., ["brand_awareness", "engagement"]
    target_audience = Column(JSON) # Demographics and interests
    budget_allocation = Column(JSON) # Budget per platform
    hashtag_strategy = Column(JSON) # Hashtags per platform
    posting_times = Column(JSON) # Optimal posting times per platform
    
    # Campaign metrics
    total_posts_planned = Column(Integer, default=0)
    total_posts_published = Column(Integer, default=0)
    engagement_target = Column(Float)
    reach_target = Column(Integer)
    
    # Status and tracking
    is_active = Column(Boolean, default=True)
    auto_publish = Column(Boolean, default=False)
    approval_required = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    posts = relationship("SocialPost", back_populates="campaign", cascade="all, delete-orphan")

class SocialPost(Base):
    __tablename__ = "social_posts"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("social_campaigns.id"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    platform = Column(SQLAlchemyEnum(SocialPlatform), nullable=False)
    content_type = Column(SQLAlchemyEnum(ContentType), nullable=False)
    
    # Scheduling
    scheduled_date = Column(DateTime(timezone=True), index=True)
    published_date = Column(DateTime(timezone=True))
    timezone = Column(String(50), default="UTC")
    
    # Content
    post_copy = Column(Text)
    hashtags = Column(JSON) # List of hashtags
    mentions = Column(JSON) # List of mentions
    media_assets = Column(JSON) # List of media URLs/IDs
    link_url = Column(String(500))
    
    # AI and Creative
    ai_generated_idea = Column(JSON)
    creative_preset_id = Column(Integer, ForeignKey("creative_presets.id"))
    tone_of_voice = Column(String(100))
    target_audience_segment = Column(String(200))
    
    # Status and Performance
    status = Column(SQLAlchemyEnum(SocialPostStatus), default=SocialPostStatus.planned, nullable=False, index=True)
    approval_notes = Column(Text)
    performance_metrics = Column(JSON) # Likes, shares, comments, etc.
    
    # Export and download tracking
    export_count = Column(Integer, default=0)
    last_exported_at = Column(DateTime(timezone=True))
    export_formats_used = Column(JSON)  # Track which formats were exported
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    campaign = relationship("SocialCampaign", back_populates="posts")
    project = relationship("Project")
    creative_preset = relationship("CreativePreset", back_populates="posts")




# Creative Presets and Templates
class CreativePreset(Base):
    __tablename__ = "creative_presets"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(SQLAlchemyEnum(CreativePresetCategory), nullable=False)
    
    # Platform and format specifications
    target_platform = Column(SQLAlchemyEnum(SocialPlatform))
    content_type = Column(SQLAlchemyEnum(ContentType))
    dimensions = Column(JSON)  # {"width": 1080, "height": 1080}
    safe_zones = Column(JSON)  # Safe area specifications
    
    # Brand guidelines
    brand_colors = Column(JSON)  # Color palette
    brand_fonts = Column(JSON)  # Font specifications
    logo_placement = Column(JSON)  # Logo positioning rules
    brand_voice_guidelines = Column(Text)
    
    # Template configuration
    template_config = Column(JSON)  # Template-specific settings
    default_prompt = Column(Text)  # Default AI generation prompt
    style_parameters = Column(JSON)  # Style settings for AI generation
    
    # Usage and performance
    usage_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    posts = relationship("SocialPost", back_populates="creative_preset")
    generated_assets = relationship("SocialAsset", back_populates="creative_preset")


# Social Media Asset Library
class SocialAsset(Base):
    __tablename__ = "social_assets"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    creative_preset_id = Column(Integer, ForeignKey("creative_presets.id"), nullable=True)
    
    # Asset identification
    name = Column(String(200), nullable=False)
    description = Column(Text)
    asset_type = Column(SQLAlchemyEnum(AssetType), nullable=False)
    file_path = Column(String(500), nullable=False)  # Storage path
    file_size = Column(Integer)  # File size in bytes
    
    # Asset metadata
    dimensions = Column(JSON)  # {"width": 1080, "height": 1080}
    duration = Column(Float)  # For video/audio assets
    format = Column(String(50))  # File format (jpg, png, mp4, etc.)
    
    # Generation metadata (for AI-generated assets)
    generation_prompt = Column(Text)
    generation_seed = Column(String(100))
    model_version = Column(String(50))
    generation_parameters = Column(JSON)
    
    # Versioning and provenance
    version = Column(Integer, default=1)
    parent_asset_id = Column(Integer, ForeignKey("social_assets.id"))
    is_original = Column(Boolean, default=True)
    
    # Usage and organization
    tags = Column(JSON)  # List of tags for organization
    folder_path = Column(String(500))  # Virtual folder structure
    usage_count = Column(Integer, default=0)
    
    # Brand compliance
    brand_compliant = Column(Boolean, default=True)
    compliance_notes = Column(Text)
    
    # Export formats and derivatives
    available_formats = Column(JSON)  # List of available export formats
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    creative_preset = relationship("CreativePreset", back_populates="generated_assets")
    parent_asset = relationship("SocialAsset", remote_side=[id])
    derivatives = relationship("SocialAsset", back_populates="parent_asset")
    post_assets = relationship("SocialPostAsset", back_populates="asset")


# Social Post Asset Association (Many-to-Many)
class SocialPostAsset(Base):
    __tablename__ = "social_post_assets"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("social_posts.id"), nullable=False)
    asset_id = Column(Integer, ForeignKey("social_assets.id"), nullable=False)
    
    # Asset usage in post
    order_index = Column(Integer, default=0)  # Order in carousel/gallery
    is_primary = Column(Boolean, default=False)  # Primary/hero asset
    export_format = Column(SQLAlchemyEnum(ExportFormat))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    post = relationship("SocialPost")
    asset = relationship("SocialAsset", back_populates="post_assets")


# Content Generation Jobs
class ContentGenerationJob(Base):
    __tablename__ = "content_generation_jobs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("social_posts.id"), nullable=True)
    creative_preset_id = Column(Integer, ForeignKey("creative_presets.id"), nullable=True)
    
    # Job details
    job_type = Column(String(50), nullable=False)  # 'text', 'image', 'video', 'carousel'
    prompt = Column(Text, nullable=False)
    parameters = Column(JSON)  # Generation parameters
    
    # Status and progress
    status = Column(SQLAlchemyEnum(GenerationStatus), default=GenerationStatus.pending)
    progress_percentage = Column(Integer, default=0)
    error_message = Column(Text)
    
    # Results
    generated_content = Column(JSON)  # Generated text/captions
    generated_assets = Column(JSON)  # List of generated asset IDs
    
    # Metadata
    estimated_credits = Column(Integer)
    actual_credits_used = Column(Integer)
    generation_time_seconds = Column(Float)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True))

    project = relationship("Project")
    post = relationship("SocialPost")
    creative_preset = relationship("CreativePreset")


# Social Calendar Events
class SocialCalendarEvent(Base):
    __tablename__ = "social_calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("social_campaigns.id"), nullable=True)
    
    # Event details
    title = Column(String(200), nullable=False)
    description = Column(Text)
    event_type = Column(String(50))  # 'post', 'campaign_start', 'campaign_end', 'review', 'holiday'
    
    # Scheduling
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True))
    all_day = Column(Boolean, default=False)
    timezone = Column(String(50), default="UTC")
    
    # Priority and status
    priority = Column(String(20), default="medium")  # 'low', 'medium', 'high', 'urgent'
    status = Column(String(20), default="planned")  # 'planned', 'in_progress', 'completed', 'cancelled'
    
    # Associations
    related_posts = Column(JSON)  # List of related post IDs
    assigned_to = Column(String(100))  # User assignment
    
    # Notifications and reminders
    reminder_minutes = Column(Integer)  # Minutes before event to remind
    notification_sent = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    campaign = relationship("SocialCampaign")


# Social Analytics and Performance
class SocialAnalytics(Base):
    __tablename__ = "social_analytics"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("social_posts.id"), nullable=True)
    campaign_id = Column(Integer, ForeignKey("social_campaigns.id"), nullable=True)
    
    # Analytics period
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    platform = Column(SQLAlchemyEnum(SocialPlatform), nullable=False)
    
    # Engagement metrics
    impressions = Column(Integer, default=0)
    reach = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    saves = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    
    # Calculated metrics
    engagement_rate = Column(Float, default=0.0)
    click_through_rate = Column(Float, default=0.0)
    
    # Additional platform-specific metrics
    platform_metrics = Column(JSON)  # Platform-specific additional metrics
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    project = relationship("Project")
    post = relationship("SocialPost")
    campaign = relationship("SocialCampaign")





