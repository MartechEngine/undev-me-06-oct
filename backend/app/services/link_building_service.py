"""
Link Building Service

Comprehensive link building service with backlink analysis, link intersect, prospect management,
and outreach campaign automation. Provides AI-powered link opportunity discovery and competitive analysis.
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
import asyncio
from app.core.logging import get_logger
import json

from app.models.link_building import (
    BacklinkProfile, Backlink, LinkIntersect, LinkProspect, 
    OutreachCampaign, OutreachAttempt, BrokenLink
)
from app.models.project import Project
from app.models.crawl_results import CrawlResult
from app.services.external_api_gateway import ExternalAPIGateway
from app.services.ai_agent_service import AIAgentService
from app.services.credit_service import CreditService

logger = get_logger(__name__)


class LinkBuildingService:
    """
    Comprehensive link building service for SEO campaigns.
    
    Provides backlink analysis, competitive link intelligence, prospect discovery,
    outreach automation, and broken link finding for effective link building.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.api_gateway = ExternalAPIGateway()
        self.ai_agent = AIAgentService(db)
        self.credit_service = CreditService(db)
    
    # Backlink Analysis
    
    async def analyze_backlink_profile(
        self,
        project_id: int,
        user_id: int,
        target_url: str,
        target_type: str = "domain",
        include_details: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze comprehensive backlink profile for a domain or page.
        
        Provides detailed backlink metrics, referring domains, link quality analysis,
        and competitive intelligence for link building strategy.
        """
        
        # Check if profile exists and is recent
        existing_profile = self.db.query(BacklinkProfile).filter(
            and_(
                BacklinkProfile.project_id == project_id,
                BacklinkProfile.target_url == target_url,
                BacklinkProfile.target_type == target_type
            )
        ).first()
        
        # Use cached data if less than 7 days old
        if existing_profile and existing_profile.last_updated > datetime.now(timezone.utc) - timedelta(days=7):
            profile_data = await self._format_backlink_profile(existing_profile, include_details)
            profile_data["from_cache"] = True
            return profile_data
        
        # Get fresh backlink data from external API
        try:
            backlink_data = await self.api_gateway.get_backlink_profile(
                target_url=target_url,
                target_type=target_type,
                include_details=include_details
            )
            
            # Create or update profile
            if existing_profile:
                profile = existing_profile
            else:
                profile = BacklinkProfile(
                    project_id=project_id,
                    target_url=target_url,
                    target_type=target_type
                )
                self.db.add(profile)
            
            # Update profile data
            profile.total_backlinks = backlink_data.get("total_backlinks", 0)
            profile.referring_domains = backlink_data.get("referring_domains", 0)
            profile.dofollow_links = backlink_data.get("dofollow_links", 0)
            profile.nofollow_links = backlink_data.get("nofollow_links", 0)
            profile.domain_rating = backlink_data.get("domain_rating")
            profile.url_rating = backlink_data.get("url_rating")
            profile.trust_flow = backlink_data.get("trust_flow")
            profile.citation_flow = backlink_data.get("citation_flow")
            profile.spam_score = backlink_data.get("spam_score")
            profile.new_links_30d = backlink_data.get("new_links_30d", 0)
            profile.lost_links_30d = backlink_data.get("lost_links_30d", 0)
            profile.link_velocity = backlink_data.get("link_velocity", 0)
            profile.top_countries = backlink_data.get("top_countries", {})
            profile.top_languages = backlink_data.get("top_languages", {})
            profile.anchor_text_distribution = backlink_data.get("anchor_text_distribution", {})
            profile.branded_anchors = backlink_data.get("branded_anchors", 0)
            profile.exact_match_anchors = backlink_data.get("exact_match_anchors", 0)
            profile.last_updated = datetime.now(timezone.utc)
            profile.next_update = datetime.now(timezone.utc) + timedelta(days=7)
            
            self.db.commit()
            self.db.refresh(profile)
            
            # Store individual backlinks if detailed analysis requested
            if include_details and backlink_data.get("backlinks"):
                await self._store_individual_backlinks(profile.id, backlink_data["backlinks"])
            
            # Format response
            profile_data = await self._format_backlink_profile(profile, include_details)
            profile_data["from_cache"] = False
            return profile_data
            
        except Exception as e:
            logger.error("Failed to analyze backlink profile", target_url=target_url, exc_info=e)
            raise Exception(f"Backlink analysis failed: {str(e)}")
    
    async def _store_individual_backlinks(self, profile_id: int, backlinks_data: List[Dict[str, Any]]):
        """Store individual backlink records."""
        
        # Clear existing backlinks for fresh data
        self.db.query(Backlink).filter(Backlink.profile_id == profile_id).delete()
        
        # Store new backlinks
        for link_data in backlinks_data:
            backlink = Backlink(
                profile_id=profile_id,
                source_url=link_data.get("source_url"),
                source_domain=link_data.get("source_domain"),
                source_title=link_data.get("source_title"),
                source_page_rank=link_data.get("source_page_rank"),
                target_url=link_data.get("target_url"),
                anchor_text=link_data.get("anchor_text"),
                link_type=link_data.get("link_type"),
                follow_type=link_data.get("follow_type"),
                placement=link_data.get("placement"),
                surrounding_text=link_data.get("surrounding_text"),
                link_context=link_data.get("link_context"),
                domain_rating=link_data.get("domain_rating"),
                page_rating=link_data.get("page_rating"),
                traffic_estimate=link_data.get("traffic_estimate"),
                first_seen=datetime.fromisoformat(link_data["first_seen"]) if link_data.get("first_seen") else None,
                last_seen=datetime.fromisoformat(link_data["last_seen"]) if link_data.get("last_seen") else None,
                status=link_data.get("status", "active"),
                source_country=link_data.get("source_country"),
                source_language=link_data.get("source_language")
            )
            self.db.add(backlink)
        
        self.db.commit()
    
    # Link Intersect Analysis
    
    async def analyze_link_intersect(
        self,
        project_id: int,
        user_id: int,
        target_domain: str,
        competitor_domains: List[str],
        analysis_depth: str = "standard"
    ) -> Dict[str, Any]:
        """
        Analyze link intersect between target domain and competitors.
        
        Identifies common linking domains, unique opportunities, and competitive
        link building prospects for strategic advantage.
        """
        
        # Check for existing recent analysis
        existing_analysis = self.db.query(LinkIntersect).filter(
            and_(
                LinkIntersect.project_id == project_id,
                LinkIntersect.target_domain == target_domain,
                LinkIntersect.analysis_date > datetime.now(timezone.utc) - timedelta(days=3)
            )
        ).first()
        
        if existing_analysis:
            return await self._format_intersect_analysis(existing_analysis)
        
        try:
            # Get backlink data for target and competitors
            target_backlinks = await self.api_gateway.get_referring_domains(
                domain=target_domain,
                limit=5000 if analysis_depth == "deep" else 2000
            )
            
            competitor_backlinks = {}
            for competitor in competitor_domains:
                competitor_backlinks[competitor] = await self.api_gateway.get_referring_domains(
                    domain=competitor,
                    limit=5000 if analysis_depth == "deep" else 2000
                )
            
            # Perform intersect analysis
            intersect_results = await self._perform_intersect_analysis(
                target_backlinks, competitor_backlinks, analysis_depth
            )
            
            # Generate opportunity scoring
            opportunity_analysis = await self._score_link_opportunities(
                intersect_results, target_domain, competitor_domains
            )
            
            # Store analysis results
            intersect = LinkIntersect(
                project_id=project_id,
                target_domain=target_domain,
                competitor_domains=competitor_domains,
                common_domains=intersect_results["common_domains"],
                unique_to_competitors=intersect_results["unique_to_competitors"],
                unique_to_target=intersect_results["unique_to_target"],
                total_intersect_domains=len(intersect_results["common_domains"]),
                total_intersect_links=intersect_results["total_intersect_links"],
                intersect_percentage=intersect_results["intersect_percentage"],
                opportunity_score=opportunity_analysis["opportunity_score"],
                high_value_prospects=opportunity_analysis["high_value_prospects"],
                analysis_date=datetime.now(timezone.utc),
                analysis_depth=analysis_depth
            )
            
            self.db.add(intersect)
            self.db.commit()
            self.db.refresh(intersect)
            
            return await self._format_intersect_analysis(intersect)
            
        except Exception as e:
            logger.error("Link intersect analysis failed", exc_info=e)
            raise Exception(f"Intersect analysis failed: {str(e)}")
    
    async def _perform_intersect_analysis(
        self,
        target_backlinks: List[Dict[str, Any]],
        competitor_backlinks: Dict[str, List[Dict[str, Any]]],
        analysis_depth: str
    ) -> Dict[str, Any]:
        """Perform the actual intersect analysis."""
        
        # Extract domain sets
        target_domains = set(link["domain"] for link in target_backlinks)
        
        all_competitor_domains = set()
        competitor_domain_sets = {}
        
        for competitor, links in competitor_backlinks.items():
            competitor_set = set(link["domain"] for link in links)
            competitor_domain_sets[competitor] = competitor_set
            all_competitor_domains.update(competitor_set)
        
        # Find intersections
        common_domains = target_domains.intersection(all_competitor_domains)
        unique_to_competitors = all_competitor_domains - target_domains
        unique_to_target = target_domains - all_competitor_domains
        
        # Calculate metrics
        total_intersect_links = sum(
            len([link for link in target_backlinks if link["domain"] in common_domains])
        )
        
        intersect_percentage = (len(common_domains) / len(target_domains)) * 100 if target_domains else 0
        
        # Format results with detailed data
        common_domains_data = []
        for domain in common_domains:
            target_links = [link for link in target_backlinks if link["domain"] == domain]
            competitor_links = {}
            
            for comp, links in competitor_backlinks.items():
                competitor_links[comp] = [link for link in links if link["domain"] == domain]
            
            common_domains_data.append({
                "domain": domain,
                "target_links": len(target_links),
                "competitor_links": {comp: len(links) for comp, links in competitor_links.items()},
                "domain_rating": target_links[0].get("domain_rating") if target_links else None,
                "traffic_estimate": target_links[0].get("traffic_estimate") if target_links else None
            })
        
        return {
            "common_domains": common_domains_data,
            "unique_to_competitors": list(unique_to_competitors),
            "unique_to_target": list(unique_to_target),
            "total_intersect_links": total_intersect_links,
            "intersect_percentage": intersect_percentage
        }
    
    # Prospect Management
    
    async def discover_link_prospects(
        self,
        project_id: int,
        user_id: int,
        target_keywords: List[str],
        prospect_types: List[str],
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Discover link building prospects based on keywords and criteria.
        
        Uses AI and external data to find high-quality link building opportunities
        with contact information and relevance scoring.
        """
        
        filters = filters or {}
        min_dr = filters.get("min_domain_rating", 20)
        min_traffic = filters.get("min_traffic", 1000)
        max_spam_score = filters.get("max_spam_score", 30)
        
        all_prospects = []
        
        for prospect_type in prospect_types:
            try:
                if prospect_type == "resource_pages":
                    prospects = await self._find_resource_page_prospects(target_keywords, filters)
                elif prospect_type == "guest_posting":
                    prospects = await self._find_guest_posting_prospects(target_keywords, filters)
                elif prospect_type == "broken_links":
                    prospects = await self._find_broken_link_prospects(target_keywords, filters)
                elif prospect_type == "competitor_backlinks":
                    prospects = await self._find_competitor_backlink_prospects(project_id, target_keywords, filters)
                else:
                    prospects = []
                
                # Add prospect type to each result
                for prospect in prospects:
                    prospect["prospect_type"] = prospect_type
                
                all_prospects.extend(prospects)
                
            except Exception as e:
                logger.error("Failed to find prospects", prospect_type=prospect_type, exc_info=e)
        
        # Score and rank prospects
        scored_prospects = await self._score_prospects(all_prospects, target_keywords)
        
        # Store top prospects in database
        stored_prospects = await self._store_prospects(project_id, scored_prospects[:100])  # Store top 100
        
        return {
            "project_id": project_id,
            "target_keywords": target_keywords,
            "prospect_types": prospect_types,
            "total_prospects_found": len(all_prospects),
            "prospects_stored": len(stored_prospects),
            "top_prospects": scored_prospects[:20],  # Return top 20
            "filters_applied": filters,
            "discovery_date": datetime.now(timezone.utc).isoformat()
        }
    
    async def _find_resource_page_prospects(
        self, 
        keywords: List[str], 
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Find resource page link building prospects."""
        
        resource_queries = []
        for keyword in keywords:
            resource_queries.extend([
                f"{keyword} resources",
                f"{keyword} links",
                f"{keyword} directory",
                f"useful {keyword} sites",
                f"best {keyword} websites"
            ])
        
        prospects = []
        for query in resource_queries[:10]:  # Limit queries
            try:
                search_results = await self.api_gateway.search_web(
                    query=query,
                    limit=20,
                    include_metrics=True
                )
                
                for result in search_results:
                    if self._is_resource_page(result):
                        prospect = await self._format_prospect(result, "resource_page")
                        if self._meets_filters(prospect, filters):
                            prospects.append(prospect)
                            
            except Exception as e:
                logger.error("Resource page search failed", query=query, exc_info=e)
        
        return prospects
    
    # Outreach Campaign Management
    
    async def create_outreach_campaign(
        self,
        project_id: int,
        user_id: int,
        campaign_name: str,
        campaign_type: str,
        email_template: str,
        target_content_url: Optional[str] = None,
        prospect_filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new outreach campaign with templates and prospect targeting.
        
        Sets up automated outreach workflow with email templates, follow-up sequences,
        and performance tracking for link building campaigns.
        """
        
        # Create campaign
        campaign = OutreachCampaign(
            project_id=project_id,
            name=campaign_name,
            campaign_type=campaign_type,
            email_template=email_template,
            target_content_url=target_content_url,
            status="active",
            start_date=datetime.now(timezone.utc)
        )
        
        self.db.add(campaign)
        self.db.commit()
        self.db.refresh(campaign)
        
        # Find and assign prospects if filters provided
        if prospect_filters:
            prospects = await self._find_campaign_prospects(project_id, prospect_filters)
            
            for prospect_data in prospects[:50]:  # Limit initial prospects
                prospect = LinkProspect(
                    project_id=project_id,
                    campaign_id=campaign.id,
                    domain=prospect_data["domain"],
                    target_url=prospect_data.get("target_url"),
                    contact_email=prospect_data.get("contact_email"),
                    contact_name=prospect_data.get("contact_name"),
                    domain_rating=prospect_data.get("domain_rating"),
                    traffic_estimate=prospect_data.get("traffic_estimate"),
                    relevance_score=prospect_data.get("relevance_score"),
                    opportunity_score=prospect_data.get("opportunity_score"),
                    content_type=prospect_data.get("content_type"),
                    link_type_target=prospect_data.get("link_type_target"),
                    pitch_angle=prospect_data.get("pitch_angle"),
                    tags=prospect_data.get("tags", [])
                )
                self.db.add(prospect)
            
            campaign.total_prospects = len(prospects[:50])
            self.db.commit()
        
        return {
            "campaign_id": campaign.id,
            "name": campaign_name,
            "type": campaign_type,
            "status": "active",
            "prospects_added": campaign.total_prospects,
            "created_date": campaign.created_at.isoformat()
        }
    
    async def execute_outreach_batch(
        self,
        campaign_id: int,
        user_id: int,
        batch_size: int = 20,
        personalization_level: str = "standard"
    ) -> Dict[str, Any]:
        """
        Execute outreach to a batch of prospects in a campaign.
        
        Sends personalized emails to prospects with AI-enhanced personalization
        and tracks delivery, opens, and responses.
        """
        
        # Get campaign and prospects
        campaign = self.db.query(OutreachCampaign).filter(
            OutreachCampaign.id == campaign_id
        ).first()
        
        if not campaign:
            raise Exception("Campaign not found")
        
        # Get prospects ready for outreach
        prospects = self.db.query(LinkProspect).filter(
            and_(
                LinkProspect.campaign_id == campaign_id,
                LinkProspect.outreach_status == "identified"
            )
        ).limit(batch_size).all()
        
        if not prospects:
            return {"message": "No prospects ready for outreach", "sent_count": 0}
        
        sent_count = 0
        failed_count = 0
        
        for prospect in prospects:
            try:
                # Generate personalized email
                personalized_email = await self._personalize_outreach_email(
                    campaign.email_template,
                    prospect,
                    campaign,
                    personalization_level
                )
                
                # Send email (mock implementation - would integrate with email service)
                send_result = await self._send_outreach_email(
                    prospect.contact_email,
                    personalized_email["subject"],
                    personalized_email["content"],
                    campaign_id
                )
                
                if send_result["success"]:
                    # Record outreach attempt
                    attempt = OutreachAttempt(
                        prospect_id=prospect.id,
                        attempt_type="initial",
                        method="email",
                        subject_line=personalized_email["subject"],
                        message_content=personalized_email["content"],
                        sent_date=datetime.now(timezone.utc),
                        outcome="pending"
                    )
                    self.db.add(attempt)
                    
                    # Update prospect status
                    prospect.outreach_status = "contacted"
                    prospect.first_contact_date = datetime.now(timezone.utc)
                    prospect.last_contact_date = datetime.now(timezone.utc)
                    
                    sent_count += 1
                else:
                    failed_count += 1
                    
            except Exception as e:
                logger.error("Failed to send outreach", email=prospect.contact_email, exc_info=e)
                failed_count += 1
        
        # Update campaign metrics
        campaign.emails_sent += sent_count
        self.db.commit()
        
        return {
            "campaign_id": campaign_id,
            "batch_size": batch_size,
            "sent_count": sent_count,
            "failed_count": failed_count,
            "remaining_prospects": len(prospects) - batch_size if len(prospects) > batch_size else 0
        }
    
    # Utility Methods
    
    async def _format_backlink_profile(self, profile: BacklinkProfile, include_details: bool) -> Dict[str, Any]:
        """Format backlink profile for API response."""
        
        data = {
            "profile_id": profile.id,
            "target_url": profile.target_url,
            "target_type": profile.target_type,
            "metrics": {
                "total_backlinks": profile.total_backlinks,
                "referring_domains": profile.referring_domains,
                "dofollow_links": profile.dofollow_links,
                "nofollow_links": profile.nofollow_links,
                "domain_rating": profile.domain_rating,
                "url_rating": profile.url_rating,
                "trust_flow": profile.trust_flow,
                "citation_flow": profile.citation_flow,
                "spam_score": profile.spam_score
            },
            "velocity": {
                "new_links_30d": profile.new_links_30d,
                "lost_links_30d": profile.lost_links_30d,
                "link_velocity": profile.link_velocity
            },
            "geographic_data": {
                "top_countries": profile.top_countries,
                "top_languages": profile.top_languages
            },
            "anchor_analysis": {
                "anchor_text_distribution": profile.anchor_text_distribution,
                "branded_anchors": profile.branded_anchors,
                "exact_match_anchors": profile.exact_match_anchors
            },
            "last_updated": profile.last_updated.isoformat(),
            "next_update": profile.next_update.isoformat() if profile.next_update else None
        }
        
        if include_details:
            # Get sample backlinks
            sample_backlinks = self.db.query(Backlink).filter(
                Backlink.profile_id == profile.id
            ).order_by(desc(Backlink.domain_rating)).limit(50).all()
            
            data["sample_backlinks"] = [
                {
                    "source_url": link.source_url,
                    "source_domain": link.source_domain,
                    "anchor_text": link.anchor_text,
                    "follow_type": link.follow_type,
                    "domain_rating": link.domain_rating,
                    "first_seen": link.first_seen.isoformat() if link.first_seen else None,
                    "status": link.status
                }
                for link in sample_backlinks
            ]
        
        return data
    
    def _is_resource_page(self, search_result: Dict[str, Any]) -> bool:
        """Determine if a search result is likely a resource page."""
        
        title = search_result.get("title", "").lower()
        url = search_result.get("url", "").lower()
        
        resource_indicators = [
            "resources", "links", "directory", "list", "tools",
            "useful", "best", "top", "recommended", "favorites"
        ]
        
        return any(indicator in title or indicator in url for indicator in resource_indicators)
    
    def _meets_filters(self, prospect: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if prospect meets filtering criteria."""
        
        if filters.get("min_domain_rating") and prospect.get("domain_rating", 0) < filters["min_domain_rating"]:
            return False
        
        if filters.get("min_traffic") and prospect.get("traffic_estimate", 0) < filters["min_traffic"]:
            return False
        
        if filters.get("max_spam_score") and prospect.get("spam_score", 100) > filters["max_spam_score"]:
            return False
        
        return True
    
    async def _send_outreach_email(
        self, 
        email: str, 
        subject: str, 
        content: str, 
        campaign_id: int
    ) -> Dict[str, Any]:
        """Send outreach email (mock implementation)."""
        
        # Mock email sending - would integrate with actual email service
        # like SendGrid, Mailgun, etc.
        
        return {
            "success": True,
            "message_id": f"msg_{campaign_id}_{email}",
            "sent_at": datetime.now(timezone.utc).isoformat()
        }




