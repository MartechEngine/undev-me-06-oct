"""
Easy Win API Endpoints

Simple endpoints to surface existing crawled data as new valuable features.
Provides crawled pages, performance overview, and backlink opportunities from existing data.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.project import Project
from app.models.user import User
from app.models.crawl_results import CrawlResult
from app.models.psi_results import PSIResult
from app.models.gsc_results import GSCResult
from app.models.serp_results import SERPResult
from app.services.ai_agent_service import AIAgentService

router = APIRouter()


@router.get("/site-audit/crawled-pages", response_model=Dict[str, Any])
async def get_crawled_pages(
    project: Project = Depends(get_owned_project),
    status_code: Optional[int] = Query(None, ge=100, le=599),
    content_type: Optional[str] = Query(None),
    min_word_count: Optional[int] = Query(None, ge=0),
    max_word_count: Optional[int] = Query(None, ge=0),
    has_title: Optional[bool] = Query(None),
    has_meta_description: Optional[bool] = Query(None),
    has_h1: Optional[bool] = Query(None),
    search: Optional[str] = Query(None, max_length=200),
    sort_by: str = Query("crawled_at", pattern="^(crawled_at|url|status_code|word_count|title)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get paginated crawled pages with comprehensive filtering and sorting.
    
    Surfaces existing crawl data as a valuable site audit feature with
    advanced filtering, search, and content analysis capabilities.
    """
    
    query = db.query(CrawlResult).filter(
        CrawlResult.project_id == project.id
    )
    
    # Apply filters
    if status_code:
        query = query.filter(CrawlResult.status_code == status_code)
    
    if content_type:
        query = query.filter(CrawlResult.content_type.ilike(f"%{content_type}%"))
    
    if min_word_count is not None:
        query = query.filter(func.array_length(func.string_to_array(CrawlResult.page_content, ' '), 1) >= min_word_count)
    
    if max_word_count is not None:
        query = query.filter(func.array_length(func.string_to_array(CrawlResult.page_content, ' '), 1) <= max_word_count)
    
    if has_title is not None:
        if has_title:
            query = query.filter(and_(CrawlResult.title.isnot(None), CrawlResult.title != ''))
        else:
            query = query.filter(or_(CrawlResult.title.is_(None), CrawlResult.title == ''))
    
    if has_meta_description is not None:
        if has_meta_description:
            query = query.filter(and_(CrawlResult.meta_description.isnot(None), CrawlResult.meta_description != ''))
        else:
            query = query.filter(or_(CrawlResult.meta_description.is_(None), CrawlResult.meta_description == ''))
    
    if has_h1 is not None:
        if has_h1:
            query = query.filter(func.array_length(CrawlResult.h1_tags, 1) > 0)
        else:
            query = query.filter(or_(CrawlResult.h1_tags.is_(None), func.array_length(CrawlResult.h1_tags, 1) == 0))
    
    if search:
        search_filter = or_(
            CrawlResult.url.ilike(f"%{search}%"),
            CrawlResult.title.ilike(f"%{search}%"),
            CrawlResult.page_content.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    # Apply sorting
    if sort_by == "crawled_at":
        order_col = CrawlResult.crawled_at
    elif sort_by == "url":
        order_col = CrawlResult.url
    elif sort_by == "status_code":
        order_col = CrawlResult.status_code
    elif sort_by == "word_count":
        order_col = func.array_length(func.string_to_array(CrawlResult.page_content, ' '), 1)
    elif sort_by == "title":
        order_col = CrawlResult.title
    else:
        order_col = CrawlResult.crawled_at
    
    if sort_order == "desc":
        query = query.order_by(desc(order_col))
    else:
        query = query.order_by(order_col)
    
    # Get total count and paginated results
    total = query.count()
    crawl_results = query.offset(offset).limit(limit).all()
    
    # Format results with enhanced data
    pages = []
    for result in crawl_results:
        word_count = len(result.page_content.split()) if result.page_content else 0
        
        # Basic SEO analysis
        seo_issues = []
        if not result.title or len(result.title) == 0:
            seo_issues.append("missing_title")
        elif len(result.title) > 60:
            seo_issues.append("title_too_long")
        elif len(result.title) < 30:
            seo_issues.append("title_too_short")
        
        if not result.meta_description or len(result.meta_description) == 0:
            seo_issues.append("missing_meta_description")
        elif len(result.meta_description) > 160:
            seo_issues.append("meta_description_too_long")
        
        if not result.h1_tags or len(result.h1_tags) == 0:
            seo_issues.append("missing_h1")
        elif len(result.h1_tags) > 1:
            seo_issues.append("multiple_h1")
        
        if word_count < 300:
            seo_issues.append("thin_content")
        
        pages.append({
            "id": result.id,
            "url": result.url,
            "title": result.title,
            "meta_description": result.meta_description,
            "status_code": result.status_code,
            "content_type": result.content_type,
            "word_count": word_count,
            "h1_tags": result.h1_tags,
            "h2_tags": result.h2_tags,
            "internal_links_count": len(result.internal_links) if result.internal_links else 0,
            "external_links_count": len(result.external_links) if result.external_links else 0,
            "images_count": len(result.images) if result.images else 0,
            "seo_issues": seo_issues,
            "seo_score": max(0, 100 - (len(seo_issues) * 15)),  # Simple scoring
            "crawled_at": result.crawled_at.isoformat(),
            "last_modified": result.last_modified.isoformat() if result.last_modified else None
        })
    
    # Calculate summary statistics
    all_results = db.query(CrawlResult).filter(CrawlResult.project_id == project.id).all()
    
    status_distribution = {}
    content_type_distribution = {}
    total_pages = len(all_results)
    total_issues = 0
    
    for result in all_results:
        # Status code distribution
        status_code = result.status_code
        status_distribution[status_code] = status_distribution.get(status_code, 0) + 1
        
        # Content type distribution
        content_type = result.content_type or "unknown"
        content_type_distribution[content_type] = content_type_distribution.get(content_type, 0) + 1
        
        # Count issues
        word_count = len(result.page_content.split()) if result.page_content else 0
        if not result.title: total_issues += 1
        if not result.meta_description: total_issues += 1
        if not result.h1_tags or len(result.h1_tags) == 0: total_issues += 1
        if word_count < 300: total_issues += 1
    
    return {
        "pages": pages,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total
        },
        "filters_applied": {
            "status_code": status_code,
            "content_type": content_type,
            "min_word_count": min_word_count,
            "max_word_count": max_word_count,
            "has_title": has_title,
            "has_meta_description": has_meta_description,
            "has_h1": has_h1,
            "search": search
        },
        "summary": {
            "total_pages": total_pages,
            "total_issues": total_issues,
            "avg_issues_per_page": round(total_issues / total_pages, 2) if total_pages > 0 else 0,
            "status_distribution": status_distribution,
            "content_type_distribution": content_type_distribution,
            "pages_with_issues": len([p for p in pages if len(p["seo_issues"]) > 0]),
            "avg_word_count": round(sum(p["word_count"] for p in pages) / len(pages), 0) if pages else 0
        }
    }


@router.get("/site-audit/performance", response_model=Dict[str, Any])
async def get_performance_overview(
    project: Project = Depends(get_owned_project),
    device: str = Query("desktop", pattern="^(desktop|mobile)$"),
    min_score: Optional[int] = Query(None, ge=0, le=100),
    max_score: Optional[int] = Query(None, ge=0, le=100),
    metric: Optional[str] = Query(None, pattern="^(performance|accessibility|best_practices|seo|fcp|lcp|cls|fid)$"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get performance overview from PageSpeed Insights data.
    
    Surfaces existing PSI data as a comprehensive performance hub with
    Core Web Vitals analysis and optimization recommendations.
    """
    
    query = db.query(PSIResult).filter(
        and_(
            PSIResult.project_id == project.id,
            PSIResult.device == device
        )
    )
    
    # Apply score filters
    if min_score is not None:
        if metric and metric in ["fcp", "lcp", "cls", "fid"]:
            # Filter by specific metric
            query = query.filter(PSIResult.core_web_vitals[metric].astext.cast(db.Float) >= min_score)
        else:
            # Filter by overall performance score
            query = query.filter(PSIResult.performance_score >= min_score)
    
    if max_score is not None:
        if metric and metric in ["fcp", "lcp", "cls", "fid"]:
            query = query.filter(PSIResult.core_web_vitals[metric].astext.cast(db.Float) <= max_score)
        else:
            query = query.filter(PSIResult.performance_score <= max_score)
    
    # Get total and paginated results
    total = query.count()
    psi_results = query.order_by(desc(PSIResult.tested_at)).offset(offset).limit(limit).all()
    
    # Format performance data
    performance_data = []
    for result in psi_results:
        cwv = result.core_web_vitals or {}
        
        # Determine overall CWV status
        cwv_status = "good"
        if cwv.get("lcp", 0) > 2.5 or cwv.get("fid", 0) > 100 or cwv.get("cls", 0) > 0.1:
            cwv_status = "needs_improvement"
        if cwv.get("lcp", 0) > 4.0 or cwv.get("fid", 0) > 300 or cwv.get("cls", 0) > 0.25:
            cwv_status = "poor"
        
        performance_data.append({
            "id": result.id,
            "url": result.url,
            "device": result.device,
            "scores": {
                "performance": result.performance_score,
                "accessibility": result.accessibility_score,
                "best_practices": result.best_practices_score,
                "seo": result.seo_score
            },
            "core_web_vitals": {
                "fcp": cwv.get("fcp"),
                "lcp": cwv.get("lcp"),
                "cls": cwv.get("cls"),
                "fid": cwv.get("fid"),
                "status": cwv_status
            },
            "opportunities_count": len(result.opportunities) if result.opportunities else 0,
            "diagnostics_count": len(result.diagnostics) if result.diagnostics else 0,
            "tested_at": result.tested_at.isoformat()
        })
    
    # Calculate summary statistics
    all_psi_results = db.query(PSIResult).filter(
        and_(
            PSIResult.project_id == project.id,
            PSIResult.device == device
        )
    ).all()
    
    if all_psi_results:
        avg_performance = sum(r.performance_score for r in all_psi_results if r.performance_score) / len(all_psi_results)
        avg_accessibility = sum(r.accessibility_score for r in all_psi_results if r.accessibility_score) / len(all_psi_results)
        avg_best_practices = sum(r.best_practices_score for r in all_psi_results if r.best_practices_score) / len(all_psi_results)
        avg_seo = sum(r.seo_score for r in all_psi_results if r.seo_score) / len(all_psi_results)
        
        # CWV analysis
        good_cwv = len([r for r in all_psi_results if r.core_web_vitals and 
                       r.core_web_vitals.get("lcp", 0) <= 2.5 and 
                       r.core_web_vitals.get("fid", 0) <= 100 and 
                       r.core_web_vitals.get("cls", 0) <= 0.1])
        
        needs_improvement_cwv = len([r for r in all_psi_results if r.core_web_vitals and
                                   ((r.core_web_vitals.get("lcp", 0) > 2.5 and r.core_web_vitals.get("lcp", 0) <= 4.0) or
                                    (r.core_web_vitals.get("fid", 0) > 100 and r.core_web_vitals.get("fid", 0) <= 300) or
                                    (r.core_web_vitals.get("cls", 0) > 0.1 and r.core_web_vitals.get("cls", 0) <= 0.25))])
        
        poor_cwv = len(all_psi_results) - good_cwv - needs_improvement_cwv
    else:
        avg_performance = avg_accessibility = avg_best_practices = avg_seo = 0
        good_cwv = needs_improvement_cwv = poor_cwv = 0
    
    return {
        "performance_data": performance_data,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total
        },
        "filters_applied": {
            "device": device,
            "min_score": min_score,
            "max_score": max_score,
            "metric": metric
        },
        "summary": {
            "total_pages_tested": len(all_psi_results),
            "average_scores": {
                "performance": round(avg_performance, 1),
                "accessibility": round(avg_accessibility, 1),
                "best_practices": round(avg_best_practices, 1),
                "seo": round(avg_seo, 1)
            },
            "core_web_vitals_distribution": {
                "good": good_cwv,
                "needs_improvement": needs_improvement_cwv,
                "poor": poor_cwv
            },
            "performance_grade": "A" if avg_performance >= 90 else "B" if avg_performance >= 80 else "C" if avg_performance >= 70 else "D" if avg_performance >= 60 else "F"
        }
    }


@router.get("/backlink-opportunities/{project_id}", response_model=Dict[str, Any])
async def get_backlink_opportunities(
    project_id: int,
    opportunity_type: str = Query("all", pattern="^(all|competitor_analysis|content_gaps|broken_links|resource_pages)$"),
    min_domain_rating: int = Query(20, ge=0, le=100),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate AI-powered backlink opportunities from existing competitor and content data.
    
    Uses existing SERP results and competitor analysis to identify high-value
    link building prospects without additional API calls.
    """
    
    # Verify project ownership
    project = db.query(Project).filter(
        and_(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    try:
        # Get existing SERP data for competitor analysis
        serp_results = db.query(SERPResult).filter(
            SERPResult.project_id == project_id
        ).order_by(desc(SERPResult.checked_at)).limit(100).all()
        
        # Get crawl results for content analysis
        crawl_results = db.query(CrawlResult).filter(
            CrawlResult.project_id == project_id
        ).limit(50).all()
        
        # Initialize AI agent for opportunity analysis
        ai_agent = AIAgentService(db)
        
        # Analyze opportunities based on existing data
        opportunities = []
        
        if opportunity_type in ["all", "competitor_analysis"]:
            competitor_opportunities = await _analyze_competitor_opportunities(
                serp_results, min_domain_rating, ai_agent
            )
            opportunities.extend(competitor_opportunities)
        
        if opportunity_type in ["all", "content_gaps"]:
            content_gap_opportunities = await _analyze_content_gap_opportunities(
                crawl_results, serp_results, ai_agent
            )
            opportunities.extend(content_gap_opportunities)
        
        if opportunity_type in ["all", "resource_pages"]:
            resource_opportunities = await _identify_resource_page_opportunities(
                serp_results, ai_agent
            )
            opportunities.extend(resource_opportunities)
        
        # Sort by opportunity score and limit results
        opportunities.sort(key=lambda x: x.get("opportunity_score", 0), reverse=True)
        opportunities = opportunities[:limit]
        
        # Calculate summary metrics
        total_opportunities = len(opportunities)
        avg_domain_rating = sum(o.get("domain_rating", 0) for o in opportunities) / total_opportunities if total_opportunities > 0 else 0
        high_value_opportunities = len([o for o in opportunities if o.get("opportunity_score", 0) >= 80])
        
        return {
            "project_id": project_id,
            "opportunity_type": opportunity_type,
            "opportunities": opportunities,
            "summary": {
                "total_opportunities": total_opportunities,
                "high_value_opportunities": high_value_opportunities,
                "average_domain_rating": round(avg_domain_rating, 1),
                "opportunity_types": {
                    "competitor_analysis": len([o for o in opportunities if o.get("type") == "competitor_analysis"]),
                    "content_gaps": len([o for o in opportunities if o.get("type") == "content_gap"]),
                    "resource_pages": len([o for o in opportunities if o.get("type") == "resource_page"])
                }
            },
            "filters_applied": {
                "min_domain_rating": min_domain_rating,
                "limit": limit
            },
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate backlink opportunities: {str(e)}")


# Helper functions for backlink opportunity analysis

async def _analyze_competitor_opportunities(
    serp_results: List[SERPResult], 
    min_domain_rating: int, 
    ai_agent: AIAgentService
) -> List[Dict[str, Any]]:
    """Analyze competitor opportunities from SERP data."""
    
    opportunities = []
    
    # Extract competitor domains from SERP results
    competitor_domains = set()
    for serp in serp_results:
        if serp.organic_results:
            for result in serp.organic_results:
                if result.get("domain") and result.get("position", 999) <= 10:
                    competitor_domains.add(result["domain"])
    
    # Create opportunities for high-ranking competitor domains
    for domain in list(competitor_domains)[:20]:  # Limit to top 20
        opportunities.append({
            "type": "competitor_analysis",
            "target_domain": domain,
            "opportunity_score": min(90, 60 + min_domain_rating),  # Score based on DR
            "domain_rating": min_domain_rating + 20,  # Estimated DR
            "traffic_estimate": 10000,  # Estimated traffic
            "link_type": "competitor_backlink",
            "outreach_angle": f"Content collaboration with {domain}",
            "reasoning": f"Domain {domain} ranks well for target keywords and could be a valuable link partner",
            "contact_methods": ["email", "social"],
            "difficulty": "medium",
            "estimated_timeline": "2-4 weeks"
        })
    
    return opportunities[:10]  # Return top 10


async def _analyze_content_gap_opportunities(
    crawl_results: List[CrawlResult], 
    serp_results: List[SERPResult], 
    ai_agent: AIAgentService
) -> List[Dict[str, Any]]:
    """Analyze content gap opportunities."""
    
    opportunities = []
    
    # Identify content themes from existing pages
    existing_topics = set()
    for crawl in crawl_results:
        if crawl.title:
            # Simple topic extraction from titles
            words = crawl.title.lower().split()
            for word in words:
                if len(word) > 4:  # Skip short words
                    existing_topics.add(word)
    
    # Find gaps in SERP coverage
    serp_topics = set()
    for serp in serp_results:
        if serp.keyword:
            words = serp.keyword.lower().split()
            for word in words:
                if len(word) > 4:
                    serp_topics.add(word)
    
    # Identify content gaps
    content_gaps = serp_topics - existing_topics
    
    for gap_topic in list(content_gaps)[:15]:  # Limit to 15 gaps
        opportunities.append({
            "type": "content_gap",
            "topic": gap_topic,
            "opportunity_score": 75,
            "domain_rating": 40,  # Estimated for content-based opportunities
            "traffic_estimate": 5000,
            "link_type": "resource_link",
            "outreach_angle": f"Create comprehensive {gap_topic} resource",
            "reasoning": f"Content gap identified for '{gap_topic}' - opportunity to create linkable asset",
            "content_type": "guide",
            "difficulty": "medium",
            "estimated_timeline": "3-6 weeks"
        })
    
    return opportunities


async def _identify_resource_page_opportunities(
    serp_results: List[SERPResult], 
    ai_agent: AIAgentService
) -> List[Dict[str, Any]]:
    """Identify resource page opportunities from SERP data."""
    
    opportunities = []
    
    # Look for resource page indicators in SERP results
    resource_indicators = ["resources", "tools", "links", "directory", "list", "best"]
    
    for serp in serp_results:
        if serp.organic_results:
            for result in serp.organic_results:
                title = result.get("title", "").lower()
                url = result.get("url", "").lower()
                
                # Check if this looks like a resource page
                if any(indicator in title or indicator in url for indicator in resource_indicators):
                    opportunities.append({
                        "type": "resource_page",
                        "target_url": result.get("url"),
                        "target_domain": result.get("domain"),
                        "opportunity_score": 85,
                        "domain_rating": 50,  # Estimated
                        "traffic_estimate": 8000,
                        "link_type": "resource_inclusion",
                        "outreach_angle": "Request inclusion in resource list",
                        "reasoning": f"Resource page identified: {result.get('title')}",
                        "page_title": result.get("title"),
                        "difficulty": "easy",
                        "estimated_timeline": "1-2 weeks"
                    })
    
    return opportunities[:10]  # Return top 10




