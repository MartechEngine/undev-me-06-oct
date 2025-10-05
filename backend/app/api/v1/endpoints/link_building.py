"""
Link Building API Endpoints

REST API endpoints for comprehensive link building features including backlink analysis,
link intersect, prospect management, and outreach campaign automation.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.project import Project
from app.models.user import User
from app.services.link_building_service import LinkBuildingService

router = APIRouter()


# Request/Response Models

class BacklinkAnalysisRequest(BaseModel):
    target_url: str = Field(..., min_length=1, max_length=2000)
    target_type: str = Field("domain", pattern="^(domain|page|subdomain)$")
    include_details: bool = Field(True)


class LinkIntersectRequest(BaseModel):
    target_domain: str = Field(..., min_length=1, max_length=500)
    competitor_domains: List[str] = Field(..., min_items=1, max_items=10)
    analysis_depth: str = Field("standard", pattern="^(quick|standard|deep)$")


class ProspectDiscoveryRequest(BaseModel):
    target_keywords: List[str] = Field(..., min_items=1, max_items=20)
    prospect_types: List[str] = Field(..., min_items=1)
    filters: Optional[Dict[str, Any]] = Field(None)


class OutreachCampaignRequest(BaseModel):
    campaign_name: str = Field(..., min_length=1, max_length=200)
    campaign_type: str = Field(..., min_length=1, max_length=50)
    email_template: str = Field(..., min_length=1)
    target_content_url: Optional[str] = Field(None, max_length=2000)
    prospect_filters: Optional[Dict[str, Any]] = Field(None)


class OutreachBatchRequest(BaseModel):
    batch_size: int = Field(20, ge=1, le=100)
    personalization_level: str = Field("standard", pattern="^(basic|standard|advanced)$")


# API Endpoints

@router.post("/backlink-analysis", response_model=Dict[str, Any])
async def analyze_backlinks(
    request: BacklinkAnalysisRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze comprehensive backlink profile for a domain or page.
    
    Provides detailed backlink metrics, referring domains, link quality analysis,
    and competitive intelligence for link building strategy.
    """
    
    link_service = LinkBuildingService(db)
    
    result = await link_service.analyze_backlink_profile(
        project_id=project.id,
        user_id=current_user.id,
        target_url=request.target_url,
        target_type=request.target_type,
        include_details=request.include_details
    )
    
    return result


@router.post("/link-intersect", response_model=Dict[str, Any])
async def analyze_link_intersect(
    request: LinkIntersectRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze link intersect between target domain and competitors.
    
    Identifies common linking domains, unique opportunities, and competitive
    link building prospects for strategic advantage.
    """
    
    link_service = LinkBuildingService(db)
    
    result = await link_service.analyze_link_intersect(
        project_id=project.id,
        user_id=current_user.id,
        target_domain=request.target_domain,
        competitor_domains=request.competitor_domains,
        analysis_depth=request.analysis_depth
    )
    
    return result


@router.post("/prospect-discovery", response_model=Dict[str, Any])
async def discover_prospects(
    request: ProspectDiscoveryRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Discover link building prospects based on keywords and criteria.
    
    Uses AI and external data to find high-quality link building opportunities
    with contact information and relevance scoring.
    """
    
    link_service = LinkBuildingService(db)
    
    result = await link_service.discover_link_prospects(
        project_id=project.id,
        user_id=current_user.id,
        target_keywords=request.target_keywords,
        prospect_types=request.prospect_types,
        filters=request.filters
    )
    
    return result


@router.get("/prospects", response_model=Dict[str, Any])
async def get_prospects(
    project: Project = Depends(get_owned_project),
    status: Optional[str] = Query(None, pattern="^(identified|contacted|responded|linked|rejected)$"),
    prospect_type: Optional[str] = Query(None),
    min_opportunity_score: Optional[float] = Query(None, ge=0, le=100),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get link building prospects for a project with filtering.
    
    Returns prospects with contact information, scoring, and outreach status
    for campaign management and follow-up.
    """
    
    from app.models.link_building import LinkProspect
    from sqlalchemy import and_
    
    query = db.query(LinkProspect).filter(
        LinkProspect.project_id == project.id
    )
    
    if status:
        query = query.filter(LinkProspect.outreach_status == status)
    
    if prospect_type:
        query = query.filter(LinkProspect.content_type == prospect_type)
    
    if min_opportunity_score is not None:
        query = query.filter(LinkProspect.opportunity_score >= min_opportunity_score)
    
    total = query.count()
    prospects = query.order_by(LinkProspect.opportunity_score.desc()).offset(offset).limit(limit).all()
    
    prospect_data = []
    for prospect in prospects:
        prospect_data.append({
            "id": prospect.id,
            "domain": prospect.domain,
            "target_url": prospect.target_url,
            "contact_email": prospect.contact_email,
            "contact_name": prospect.contact_name,
            "domain_rating": prospect.domain_rating,
            "traffic_estimate": prospect.traffic_estimate,
            "relevance_score": prospect.relevance_score,
            "opportunity_score": prospect.opportunity_score,
            "outreach_status": prospect.outreach_status,
            "content_type": prospect.content_type,
            "link_type_target": prospect.link_type_target,
            "pitch_angle": prospect.pitch_angle,
            "tags": prospect.tags,
            "first_contact_date": prospect.first_contact_date.isoformat() if prospect.first_contact_date else None,
            "last_contact_date": prospect.last_contact_date.isoformat() if prospect.last_contact_date else None,
            "created_at": prospect.created_at.isoformat()
        })
    
    return {
        "prospects": prospect_data,
        "total": total,
        "limit": limit,
        "offset": offset
    }


@router.post("/campaigns", response_model=Dict[str, Any])
async def create_campaign(
    request: OutreachCampaignRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new outreach campaign with templates and prospect targeting.
    
    Sets up automated outreach workflow with email templates, follow-up sequences,
    and performance tracking for link building campaigns.
    """
    
    link_service = LinkBuildingService(db)
    
    result = await link_service.create_outreach_campaign(
        project_id=project.id,
        user_id=current_user.id,
        campaign_name=request.campaign_name,
        campaign_type=request.campaign_type,
        email_template=request.email_template,
        target_content_url=request.target_content_url,
        prospect_filters=request.prospect_filters
    )
    
    return result


@router.get("/campaigns", response_model=List[Dict[str, Any]])
async def get_campaigns(
    project: Project = Depends(get_owned_project),
    status: Optional[str] = Query(None, pattern="^(active|paused|completed|archived)$"),
    campaign_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Get outreach campaigns for a project with filtering.
    
    Returns campaign details, performance metrics, and prospect counts
    for campaign management and optimization.
    """
    
    from app.models.link_building import OutreachCampaign
    
    query = db.query(OutreachCampaign).filter(
        OutreachCampaign.project_id == project.id
    )
    
    if status:
        query = query.filter(OutreachCampaign.status == status)
    
    if campaign_type:
        query = query.filter(OutreachCampaign.campaign_type == campaign_type)
    
    campaigns = query.order_by(OutreachCampaign.created_at.desc()).all()
    
    campaign_data = []
    for campaign in campaigns:
        campaign_data.append({
            "id": campaign.id,
            "name": campaign.name,
            "description": campaign.description,
            "campaign_type": campaign.campaign_type,
            "status": campaign.status,
            "start_date": campaign.start_date.isoformat() if campaign.start_date else None,
            "end_date": campaign.end_date.isoformat() if campaign.end_date else None,
            "target_content_url": campaign.target_content_url,
            "performance": {
                "total_prospects": campaign.total_prospects,
                "emails_sent": campaign.emails_sent,
                "responses_received": campaign.responses_received,
                "links_acquired": campaign.links_acquired,
                "response_rate": campaign.response_rate,
                "success_rate": campaign.success_rate
            },
            "goals": {
                "target_links": campaign.target_links,
                "target_domains": campaign.target_domains,
                "budget": campaign.budget
            },
            "created_at": campaign.created_at.isoformat()
        })
    
    return campaign_data


@router.post("/campaigns/{campaign_id}/outreach", response_model=Dict[str, Any])
async def execute_outreach(
    campaign_id: int,
    request: OutreachBatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Execute outreach to a batch of prospects in a campaign.
    
    Sends personalized emails to prospects with AI-enhanced personalization
    and tracks delivery, opens, and responses.
    """
    
    link_service = LinkBuildingService(db)
    
    result = await link_service.execute_outreach_batch(
        campaign_id=campaign_id,
        user_id=current_user.id,
        batch_size=request.batch_size,
        personalization_level=request.personalization_level
    )
    
    return result


@router.get("/campaigns/{campaign_id}/prospects", response_model=Dict[str, Any])
async def get_campaign_prospects(
    campaign_id: int,
    status: Optional[str] = Query(None, pattern="^(identified|contacted|responded|linked|rejected)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get prospects for a specific campaign with filtering.
    
    Returns campaign-specific prospects with outreach history and status
    for detailed campaign management.
    """
    
    from app.models.link_building import LinkProspect
    
    query = db.query(LinkProspect).filter(
        LinkProspect.campaign_id == campaign_id
    )
    
    if status:
        query = query.filter(LinkProspect.outreach_status == status)
    
    total = query.count()
    prospects = query.order_by(LinkProspect.opportunity_score.desc()).offset(offset).limit(limit).all()
    
    prospect_data = []
    for prospect in prospects:
        # Get outreach attempts
        attempts = []
        for attempt in prospect.outreach_attempts:
            attempts.append({
                "id": attempt.id,
                "attempt_type": attempt.attempt_type,
                "method": attempt.method,
                "subject_line": attempt.subject_line,
                "sent_date": attempt.sent_date.isoformat() if attempt.sent_date else None,
                "response_received": attempt.response_received,
                "response_date": attempt.response_date.isoformat() if attempt.response_date else None,
                "outcome": attempt.outcome,
                "link_acquired": attempt.link_acquired
            })
        
        prospect_data.append({
            "id": prospect.id,
            "domain": prospect.domain,
            "target_url": prospect.target_url,
            "contact_email": prospect.contact_email,
            "contact_name": prospect.contact_name,
            "opportunity_score": prospect.opportunity_score,
            "outreach_status": prospect.outreach_status,
            "outreach_attempts": attempts,
            "notes": prospect.notes,
            "tags": prospect.tags
        })
    
    return {
        "campaign_id": campaign_id,
        "prospects": prospect_data,
        "total": total,
        "limit": limit,
        "offset": offset
    }


@router.get("/broken-links", response_model=Dict[str, Any])
async def find_broken_links(
    project: Project = Depends(get_owned_project),
    target_keywords: List[str] = Query(...),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Find broken link opportunities for link building.
    
    Identifies broken links on target sites that can be replaced
    with working links to relevant content.
    """
    
    link_service = LinkBuildingService(db)
    
    try:
        # Find broken link opportunities
        broken_links = await link_service._find_broken_link_prospects(target_keywords, {})
        
        # Store opportunities in database
        from app.models.link_building import BrokenLink
        
        stored_links = []
        for link_data in broken_links[:limit]:
            broken_link = BrokenLink(
                project_id=project.id,
                source_url=link_data.get("source_url"),
                source_domain=link_data.get("source_domain"),
                source_title=link_data.get("source_title"),
                broken_url=link_data.get("broken_url"),
                anchor_text=link_data.get("anchor_text"),
                link_context=link_data.get("link_context"),
                replacement_url=link_data.get("replacement_url"),
                relevance_score=link_data.get("relevance_score"),
                discovered_date=datetime.now(timezone.utc),
                last_checked=datetime.now(timezone.utc)
            )
            db.add(broken_link)
            stored_links.append(link_data)
        
        db.commit()
        
        return {
            "project_id": project.id,
            "target_keywords": target_keywords,
            "broken_links": stored_links,
            "total_found": len(broken_links),
            "stored_count": len(stored_links)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to find broken links: {str(e)}")


@router.get("/competitor-backlinks", response_model=Dict[str, Any])
async def get_competitor_backlinks(
    competitor_domain: str = Query(..., min_length=1, max_length=500),
    min_domain_rating: int = Query(20, ge=0, le=100),
    limit: int = Query(100, ge=1, le=1000),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get backlinks for a competitor domain.
    
    Provides competitive intelligence by showing which sites link to competitors
    for potential link building opportunities.
    """
    
    link_service = LinkBuildingService(db)
    
    try:
        # Get competitor backlinks
        backlinks = await link_service.api_gateway.get_domain_backlinks(
            domain=competitor_domain,
            limit=limit,
            min_domain_rating=min_domain_rating
        )
        
        # Analyze for link building opportunities
        opportunities = []
        for backlink in backlinks:
            if backlink.get("follow_type") == "dofollow" and backlink.get("domain_rating", 0) >= min_domain_rating:
                opportunities.append({
                    "source_domain": backlink.get("source_domain"),
                    "source_url": backlink.get("source_url"),
                    "anchor_text": backlink.get("anchor_text"),
                    "domain_rating": backlink.get("domain_rating"),
                    "traffic_estimate": backlink.get("traffic_estimate"),
                    "link_context": backlink.get("link_context"),
                    "opportunity_type": "competitor_backlink"
                })
        
        return {
            "competitor_domain": competitor_domain,
            "total_backlinks": len(backlinks),
            "opportunities": opportunities,
            "filters_applied": {
                "min_domain_rating": min_domain_rating,
                "limit": limit
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get competitor backlinks: {str(e)}")


@router.get("/link-building-stats", response_model=Dict[str, Any])
async def get_link_building_stats(
    project: Project = Depends(get_owned_project),
    timeframe: str = Query("30d", pattern="^(7d|30d|90d|1y)$"),
    db: Session = Depends(get_db)
):
    """
    Get link building statistics and performance metrics.
    
    Returns campaign performance, prospect conversion rates, and overall
    link building progress for the project.
    """
    
    from app.models.link_building import LinkProspect, OutreachCampaign, OutreachAttempt
    from datetime import timedelta
    
    # Calculate timeframe
    if timeframe == "7d":
        start_date = datetime.now(timezone.utc) - timedelta(days=7)
    elif timeframe == "30d":
        start_date = datetime.now(timezone.utc) - timedelta(days=30)
    elif timeframe == "90d":
        start_date = datetime.now(timezone.utc) - timedelta(days=90)
    else:  # 1y
        start_date = datetime.now(timezone.utc) - timedelta(days=365)
    
    # Get campaign stats
    campaigns = db.query(OutreachCampaign).filter(
        and_(
            OutreachCampaign.project_id == project.id,
            OutreachCampaign.created_at >= start_date
        )
    ).all()
    
    # Get prospect stats
    prospects = db.query(LinkProspect).filter(
        and_(
            LinkProspect.project_id == project.id,
            LinkProspect.created_at >= start_date
        )
    ).all()
    
    # Calculate metrics
    total_campaigns = len(campaigns)
    active_campaigns = len([c for c in campaigns if c.status == "active"])
    total_prospects = len(prospects)
    contacted_prospects = len([p for p in prospects if p.outreach_status in ["contacted", "responded", "linked"]])
    linked_prospects = len([p for p in prospects if p.outreach_status == "linked"])
    
    # Response and success rates
    total_emails_sent = sum(c.emails_sent for c in campaigns)
    total_responses = sum(c.responses_received for c in campaigns)
    total_links_acquired = sum(c.links_acquired for c in campaigns)
    
    response_rate = (total_responses / total_emails_sent * 100) if total_emails_sent > 0 else 0
    success_rate = (total_links_acquired / total_emails_sent * 100) if total_emails_sent > 0 else 0
    
    # Prospect status distribution
    status_distribution = {}
    for prospect in prospects:
        status = prospect.outreach_status
        status_distribution[status] = status_distribution.get(status, 0) + 1
    
    return {
        "project_id": project.id,
        "timeframe": timeframe,
        "campaigns": {
            "total": total_campaigns,
            "active": active_campaigns,
            "completed": len([c for c in campaigns if c.status == "completed"])
        },
        "prospects": {
            "total": total_prospects,
            "contacted": contacted_prospects,
            "linked": linked_prospects,
            "status_distribution": status_distribution
        },
        "performance": {
            "emails_sent": total_emails_sent,
            "responses_received": total_responses,
            "links_acquired": total_links_acquired,
            "response_rate": round(response_rate, 2),
            "success_rate": round(success_rate, 2)
        },
        "conversion_funnel": {
            "prospects_to_contacted": round((contacted_prospects / total_prospects * 100), 2) if total_prospects > 0 else 0,
            "contacted_to_linked": round((linked_prospects / contacted_prospects * 100), 2) if contacted_prospects > 0 else 0,
            "overall_conversion": round((linked_prospects / total_prospects * 100), 2) if total_prospects > 0 else 0
        }
    }




