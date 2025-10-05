"""
Link Building Models

Database models for backlink analysis, link intersect, outreach campaigns, and link opportunities.
Supports comprehensive link building workflow with prospect management and campaign tracking.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db.sql_types import JSONBType
from datetime import datetime, timezone

from app.db.base import Base


class BacklinkProfile(Base):
    """
    Backlink profile data for domains and pages.
    
    Stores comprehensive backlink metrics, referring domains, and link quality analysis
    for competitive intelligence and link building strategy.
    """
    __tablename__ = "backlink_profiles"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Target data
    target_url = Column(String(2000), nullable=False)
    target_type = Column(String(20), default="domain")  # domain, page, subdomain
    
    # Backlink metrics
    total_backlinks = Column(Integer, default=0)
    referring_domains = Column(Integer, default=0)
    dofollow_links = Column(Integer, default=0)
    nofollow_links = Column(Integer, default=0)
    
    # Quality metrics
    domain_rating = Column(Float)  # DR/DA score (0-100)
    url_rating = Column(Float)    # UR/PA score (0-100)
    trust_flow = Column(Float)    # Trust metrics
    citation_flow = Column(Float)
    spam_score = Column(Float)    # Spam risk (0-100)
    
    # Link velocity
    new_links_30d = Column(Integer, default=0)
    lost_links_30d = Column(Integer, default=0)
    link_velocity = Column(Float)  # Links gained per month
    
    # Geographic and language data
    top_countries = Column(JSONBType())  # Country distribution
    top_languages = Column(JSONBType())  # Language distribution
    
    # Anchor text analysis
    anchor_text_distribution = Column(JSONBType())  # Anchor text breakdown
    branded_anchors = Column(Float)  # Percentage of branded anchors
    exact_match_anchors = Column(Float)  # Percentage of exact match
    
    # Data source and freshness
    data_source = Column(String(50), default="DataForSEO")
    last_updated = Column(DateTime(timezone=True), nullable=False)
    next_update = Column(DateTime(timezone=True))
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project", back_populates="backlink_profiles")
    backlinks = relationship("Backlink", back_populates="profile", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_backlink_profiles_project_url', 'project_id', 'target_url'),
        Index('idx_backlink_profiles_updated', 'last_updated'),
        Index('idx_backlink_profiles_dr', 'domain_rating'),
    )


class Backlink(Base):
    """
    Individual backlink records with detailed analysis.
    
    Stores specific backlink data including source page, anchor text, link attributes,
    and quality metrics for detailed link analysis.
    """
    __tablename__ = "backlinks"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("backlink_profiles.id"), nullable=False)
    
    # Source page data
    source_url = Column(String(2000), nullable=False)
    source_domain = Column(String(500), nullable=False)
    source_title = Column(Text)
    source_page_rank = Column(Float)  # Page authority/rank
    
    # Target data
    target_url = Column(String(2000), nullable=False)
    
    # Link attributes
    anchor_text = Column(Text)
    link_type = Column(String(20))  # text, image, redirect, form
    follow_type = Column(String(20))  # dofollow, nofollow, ugc, sponsored
    placement = Column(String(50))   # content, sidebar, footer, navigation
    
    # Context analysis
    surrounding_text = Column(Text)  # Text around the link
    link_context = Column(String(100))  # editorial, user-generated, etc.
    
    # Quality metrics
    domain_rating = Column(Float)    # Source domain DR/DA
    page_rating = Column(Float)      # Source page UR/PA
    traffic_estimate = Column(Integer)  # Estimated monthly traffic
    
    # Discovery data
    first_seen = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    status = Column(String(20), default="active")  # active, lost, broken
    
    # Geographic data
    source_country = Column(String(10))
    source_language = Column(String(10))
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    profile = relationship("BacklinkProfile", back_populates="backlinks")
    
    # Indexes
    __table_args__ = (
        Index('idx_backlinks_source_domain', 'source_domain'),
        Index('idx_backlinks_target_url', 'target_url'),
        Index('idx_backlinks_status', 'status'),
        Index('idx_backlinks_first_seen', 'first_seen'),
    )


class LinkIntersect(Base):
    """
    Link intersect analysis between domains.
    
    Identifies common linking domains between competitors for link building opportunities
    and competitive intelligence.
    """
    __tablename__ = "link_intersects"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Analysis targets
    target_domain = Column(String(500), nullable=False)  # Our domain
    competitor_domains = Column(JSONBType(), nullable=False)   # Competitor domains list
    
    # Intersect results
    common_domains = Column(JSONBType())      # Domains linking to both
    unique_to_competitors = Column(JSONBType())  # Domains only linking to competitors
    unique_to_target = Column(JSONBType())    # Domains only linking to us
    
    # Metrics
    total_intersect_domains = Column(Integer, default=0)
    total_intersect_links = Column(Integer, default=0)
    intersect_percentage = Column(Float)  # Percentage of overlap
    
    # Opportunity scoring
    opportunity_score = Column(Float)    # Overall opportunity score (0-100)
    high_value_prospects = Column(JSONBType()) # Top prospect domains
    
    # Analysis metadata
    analysis_date = Column(DateTime(timezone=True), nullable=False)
    analysis_depth = Column(String(20), default="standard")  # quick, standard, deep
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    
    # Indexes
    __table_args__ = (
        Index('idx_link_intersects_project_target', 'project_id', 'target_domain'),
        Index('idx_link_intersects_date', 'analysis_date'),
    )


class LinkProspect(Base):
    """
    Link building prospects and opportunities.
    
    Manages potential link building targets with contact information,
    outreach status, and opportunity scoring.
    """
    __tablename__ = "link_prospects"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Prospect data
    domain = Column(String(500), nullable=False)
    target_url = Column(String(2000))  # Specific page for outreach
    contact_email = Column(String(200))
    contact_name = Column(String(200))
    
    # Opportunity metrics
    domain_rating = Column(Float)
    traffic_estimate = Column(Integer)
    relevance_score = Column(Float)    # Content relevance (0-100)
    opportunity_score = Column(Float)  # Overall opportunity (0-100)
    
    # Outreach status
    outreach_status = Column(String(30), default="identified")  # identified, contacted, responded, linked, rejected
    first_contact_date = Column(DateTime(timezone=True))
    last_contact_date = Column(DateTime(timezone=True))
    response_date = Column(DateTime(timezone=True))
    
    # Campaign tracking
    campaign_id = Column(Integer, ForeignKey("outreach_campaigns.id"))
    outreach_method = Column(String(50))  # email, social, form, phone
    
    # Content context
    content_type = Column(String(50))     # blog, resource, directory, etc.
    link_type_target = Column(String(50)) # guest_post, resource_link, mention, etc.
    pitch_angle = Column(Text)            # Outreach angle/pitch
    
    # Notes and tracking
    notes = Column(Text)
    tags = Column(JSONBType())  # Categorization tags
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    campaign = relationship("OutreachCampaign", back_populates="prospects")
    outreach_attempts = relationship("OutreachAttempt", back_populates="prospect", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_link_prospects_project_status', 'project_id', 'outreach_status'),
        Index('idx_link_prospects_domain', 'domain'),
        Index('idx_link_prospects_opportunity', 'opportunity_score'),
    )


class OutreachCampaign(Base):
    """
    Link building outreach campaigns.
    
    Organizes link building efforts into campaigns with templates, tracking,
    and performance metrics.
    """
    __tablename__ = "outreach_campaigns"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Campaign details
    name = Column(String(200), nullable=False)
    description = Column(Text)
    campaign_type = Column(String(50))  # guest_posting, resource_outreach, broken_link, etc.
    
    # Campaign status
    status = Column(String(20), default="active")  # active, paused, completed, archived
    start_date = Column(DateTime(timezone=True))
    end_date = Column(DateTime(timezone=True))
    
    # Templates and content
    email_template = Column(Text)
    follow_up_template = Column(Text)
    target_content_url = Column(String(2000))  # Content being promoted
    
    # Performance metrics
    total_prospects = Column(Integer, default=0)
    emails_sent = Column(Integer, default=0)
    responses_received = Column(Integer, default=0)
    links_acquired = Column(Integer, default=0)
    response_rate = Column(Float, default=0.0)
    success_rate = Column(Float, default=0.0)
    
    # Goals and targets
    target_links = Column(Integer)
    target_domains = Column(Integer)
    budget = Column(Float)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    prospects = relationship("LinkProspect", back_populates="campaign")
    
    # Indexes
    __table_args__ = (
        Index('idx_outreach_campaigns_project_status', 'project_id', 'status'),
        Index('idx_outreach_campaigns_type', 'campaign_type'),
    )


class OutreachAttempt(Base):
    """
    Individual outreach attempts and communications.
    
    Tracks specific outreach communications with prospects including
    emails, responses, and follow-ups.
    """
    __tablename__ = "outreach_attempts"

    id = Column(Integer, primary_key=True, index=True)
    prospect_id = Column(Integer, ForeignKey("link_prospects.id"), nullable=False)
    
    # Attempt details
    attempt_type = Column(String(30), nullable=False)  # initial, follow_up, response
    method = Column(String(30))  # email, social, form, phone
    
    # Communication data
    subject_line = Column(String(500))
    message_content = Column(Text)
    sent_date = Column(DateTime(timezone=True))
    
    # Response tracking
    response_received = Column(Boolean, default=False)
    response_date = Column(DateTime(timezone=True))
    response_content = Column(Text)
    response_sentiment = Column(String(20))  # positive, neutral, negative
    
    # Outcome
    outcome = Column(String(30))  # pending, responded, ignored, bounced, unsubscribed
    link_acquired = Column(Boolean, default=False)
    link_url = Column(String(2000))  # URL of acquired link
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    prospect = relationship("LinkProspect", back_populates="outreach_attempts")
    
    # Indexes
    __table_args__ = (
        Index('idx_outreach_attempts_prospect_date', 'prospect_id', 'sent_date'),
        Index('idx_outreach_attempts_outcome', 'outcome'),
    )


class BrokenLink(Base):
    """
    Broken link opportunities for link building.
    
    Identifies broken links on target sites that can be replaced
    with working links to relevant content.
    """
    __tablename__ = "broken_links"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Source page data
    source_url = Column(String(2000), nullable=False)
    source_domain = Column(String(500), nullable=False)
    source_title = Column(Text)
    
    # Broken link data
    broken_url = Column(String(2000), nullable=False)
    anchor_text = Column(Text)
    link_context = Column(Text)  # Surrounding text
    
    # Replacement opportunity
    replacement_url = Column(String(2000))  # Our content to suggest
    relevance_score = Column(Float)         # How relevant our content is
    
    # Discovery data
    discovered_date = Column(DateTime(timezone=True), nullable=False)
    last_checked = Column(DateTime(timezone=True))
    status = Column(String(20), default="active")  # active, fixed, contacted, acquired
    
    # Contact and outreach
    contact_attempted = Column(Boolean, default=False)
    contact_date = Column(DateTime(timezone=True))
    response_received = Column(Boolean, default=False)
    link_acquired = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    project = relationship("Project")
    
    # Indexes
    __table_args__ = (
        Index('idx_broken_links_project_status', 'project_id', 'status'),
        Index('idx_broken_links_source_domain', 'source_domain'),
        Index('idx_broken_links_discovered', 'discovered_date'),
    )





