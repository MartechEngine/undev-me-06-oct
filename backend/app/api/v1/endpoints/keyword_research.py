"""
Keyword Research API Endpoints

Enhanced keyword research endpoints with content gap analysis, topic ideas, and keyword management.
Provides AI-powered keyword discovery and competitive analysis capabilities.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.project import Project
from app.models.user import User
from app.services.keyword_research_service import KeywordResearchService

router = APIRouter()


# Request/Response Models

class ContentGapAnalysisRequest(BaseModel):
    competitor_domains: Optional[List[str]] = Field(None, max_items=10)
    target_topics: Optional[List[str]] = Field(None, max_items=20)
    analysis_depth: str = Field("standard", pattern="^(quick|standard|deep)$")


class TopicIdeasRequest(BaseModel):
    seed_keywords: List[str] = Field(..., min_items=1, max_items=20)
    target_audience: Optional[str] = Field(None, max_length=200)
    content_type: Optional[str] = Field(None, max_length=100)
    industry: Optional[str] = Field(None, max_length=100)
    idea_count: int = Field(50, ge=10, le=200)


class CreateKeywordListRequest(BaseModel):
    list_name: str = Field(..., min_length=1, max_length=200)
    keywords: List[str] = Field(..., min_items=1, max_items=1000)
    description: Optional[str] = Field(None, max_length=1000)
    tags: Optional[List[str]] = Field(None, max_items=20)


class KeywordClusterRequest(BaseModel):
    keywords: List[str] = Field(..., min_items=2, max_items=500)
    cluster_method: str = Field("semantic", pattern="^(semantic|intent|volume)$")


# API Endpoints

@router.post("/content-gap-analysis", response_model=Dict[str, Any])
async def analyze_content_gaps(
    request: ContentGapAnalysisRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze content gaps by comparing existing content vs competitor keywords.
    
    Uses AI to identify missing topics, keyword opportunities, and content themes
    that competitors rank for but the target site doesn't cover.
    """
    
    keyword_service = KeywordResearchService(db)
    
    result = await keyword_service.analyze_content_gaps(
        project_id=project.id,
        user_id=current_user.id,
        competitor_domains=request.competitor_domains,
        target_topics=request.target_topics,
        analysis_depth=request.analysis_depth
    )
    
    return result


@router.post("/topic-ideas", response_model=Dict[str, Any])
async def generate_topic_ideas(
    request: TopicIdeasRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate AI-powered topic ideas based on seed keywords and context.
    
    Uses project memory, competitor analysis, and trending data to suggest
    relevant content topics with SEO potential.
    """
    
    keyword_service = KeywordResearchService(db)
    
    result = await keyword_service.generate_topic_ideas(
        project_id=project.id,
        user_id=current_user.id,
        seed_keywords=request.seed_keywords,
        target_audience=request.target_audience,
        content_type=request.content_type,
        industry=request.industry,
        idea_count=request.idea_count
    )
    
    return result


@router.post("/keyword-lists", response_model=Dict[str, Any])
async def create_keyword_list(
    request: CreateKeywordListRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new keyword list for organization and tracking.
    
    Analyzes keywords for metrics and stores them in project memory
    for easy access and management.
    """
    
    keyword_service = KeywordResearchService(db)
    
    result = await keyword_service.create_keyword_list(
        project_id=project.id,
        user_id=current_user.id,
        list_name=request.list_name,
        keywords=request.keywords,
        description=request.description,
        tags=request.tags
    )
    
    return result


@router.get("/keyword-lists", response_model=List[Dict[str, Any]])
async def get_keyword_lists(
    project: Project = Depends(get_owned_project),
    tags: Optional[List[str]] = Query(None),
    search: Optional[str] = Query(None, max_length=200),
    db: Session = Depends(get_db)
):
    """
    Get keyword lists for a project with filtering.
    
    Supports filtering by tags and search terms to find specific
    keyword collections.
    """
    
    keyword_service = KeywordResearchService(db)
    
    result = await keyword_service.get_keyword_lists(
        project_id=project.id,
        tags=tags,
        search=search
    )
    
    return result


@router.post("/keyword-clusters", response_model=Dict[str, Any])
async def analyze_keyword_clusters(
    request: KeywordClusterRequest,
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze and cluster keywords by semantic similarity or search intent.
    
    Groups related keywords together for better content planning
    and SEO strategy development.
    """
    
    keyword_service = KeywordResearchService(db)
    
    result = await keyword_service.analyze_keyword_clusters(
        project_id=project.id,
        keywords=request.keywords,
        cluster_method=request.cluster_method
    )
    
    return result


@router.get("/keyword-suggestions", response_model=Dict[str, Any])
async def get_keyword_suggestions(
    seed_keyword: str = Query(..., min_length=1, max_length=200),
    suggestion_type: str = Query("related", pattern="^(related|questions|prepositions|comparisons)$"),
    limit: int = Query(50, ge=10, le=200),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get keyword suggestions based on a seed keyword.
    
    Provides related keywords, question-based keywords, preposition keywords,
    and comparison keywords for content ideation.
    """
    
    keyword_service = KeywordResearchService(db)
    
    # Get keyword suggestions from external API
    try:
        if suggestion_type == "related":
            suggestions = await keyword_service.api_gateway.get_related_keywords(
                seed_keyword, limit=limit
            )
        elif suggestion_type == "questions":
            suggestions = await keyword_service.api_gateway.get_question_keywords(
                seed_keyword, limit=limit
            )
        elif suggestion_type == "prepositions":
            suggestions = await keyword_service.api_gateway.get_preposition_keywords(
                seed_keyword, limit=limit
            )
        elif suggestion_type == "comparisons":
            suggestions = await keyword_service.api_gateway.get_comparison_keywords(
                seed_keyword, limit=limit
            )
        else:
            suggestions = []
        
        return {
            "seed_keyword": seed_keyword,
            "suggestion_type": suggestion_type,
            "suggestions": suggestions,
            "total_suggestions": len(suggestions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get keyword suggestions: {str(e)}")


@router.get("/keyword-metrics", response_model=Dict[str, Any])
async def get_keyword_metrics(
    keywords: List[str] = Query(..., max_items=100),
    include_trends: bool = Query(False),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get detailed metrics for a list of keywords.
    
    Returns search volume, competition, CPC, difficulty, and optional
    trend data for keyword analysis and prioritization.
    """
    
    keyword_service = KeywordResearchService(db)
    
    try:
        # Analyze keywords in batch
        keyword_metrics = await keyword_service._batch_analyze_keywords(keywords)
        
        # Add trend data if requested
        if include_trends:
            for metric in keyword_metrics:
                try:
                    trend_data = await keyword_service.api_gateway.get_keyword_trends(
                        metric["keyword"], timeframe="12m"
                    )
                    metric["trend_data"] = trend_data
                except Exception:
                    metric["trend_data"] = []
        
        # Calculate summary statistics
        total_volume = sum(m.get("search_volume", 0) for m in keyword_metrics)
        avg_difficulty = sum(m.get("difficulty", 0) for m in keyword_metrics) / len(keyword_metrics) if keyword_metrics else 0
        avg_cpc = sum(m.get("cpc", 0) for m in keyword_metrics) / len(keyword_metrics) if keyword_metrics else 0
        
        return {
            "keywords": keyword_metrics,
            "summary": {
                "total_keywords": len(keywords),
                "total_search_volume": total_volume,
                "average_difficulty": round(avg_difficulty, 2),
                "average_cpc": round(avg_cpc, 2),
                "high_volume_keywords": len([m for m in keyword_metrics if m.get("search_volume", 0) > 1000]),
                "low_competition_keywords": len([m for m in keyword_metrics if m.get("competition", 1) < 0.3])
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get keyword metrics: {str(e)}")


@router.get("/competitor-keywords", response_model=Dict[str, Any])
async def get_competitor_keywords(
    competitor_domain: str = Query(..., min_length=1, max_length=200),
    min_position: int = Query(1, ge=1, le=100),
    max_position: int = Query(50, ge=1, le=100),
    limit: int = Query(100, ge=10, le=1000),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get keywords that a competitor domain ranks for.
    
    Provides competitive intelligence by showing which keywords
    competitors are ranking for within specified position ranges.
    """
    
    keyword_service = KeywordResearchService(db)
    
    try:
        # Get competitor keywords
        competitor_keywords = await keyword_service.api_gateway.get_domain_keywords(
            domain=competitor_domain,
            limit=limit,
            min_position=min_position,
            max_position=max_position
        )
        
        # Analyze keyword themes
        themes = keyword_service._extract_keyword_themes(competitor_keywords)
        
        # Calculate metrics
        total_volume = sum(k.get("search_volume", 0) for k in competitor_keywords)
        avg_position = sum(k.get("position", 0) for k in competitor_keywords) / len(competitor_keywords) if competitor_keywords else 0
        
        return {
            "competitor_domain": competitor_domain,
            "keywords": competitor_keywords,
            "themes": themes[:20],  # Top 20 themes
            "summary": {
                "total_keywords": len(competitor_keywords),
                "total_search_volume": total_volume,
                "average_position": round(avg_position, 1),
                "top_10_keywords": len([k for k in competitor_keywords if k.get("position", 999) <= 10]),
                "high_volume_keywords": len([k for k in competitor_keywords if k.get("search_volume", 0) > 1000])
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get competitor keywords: {str(e)}")


@router.get("/trending-keywords", response_model=Dict[str, Any])
async def get_trending_keywords(
    industry: Optional[str] = Query(None, max_length=100),
    region: str = Query("US", max_length=10),
    timeframe: str = Query("7d", pattern="^(1d|7d|30d|90d)$"),
    limit: int = Query(50, ge=10, le=200),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db)
):
    """
    Get trending keywords for an industry or region.
    
    Identifies keywords with increasing search interest
    for timely content opportunities.
    """
    
    keyword_service = KeywordResearchService(db)
    
    try:
        # Get trending keywords
        trending_keywords = await keyword_service.api_gateway.get_trending_keywords(
            industry=industry,
            region=region,
            timeframe=timeframe,
            limit=limit
        )
        
        return {
            "industry": industry,
            "region": region,
            "timeframe": timeframe,
            "trending_keywords": trending_keywords,
            "total_trends": len(trending_keywords)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get trending keywords: {str(e)}")


@router.get("/search-intent-analysis", response_model=Dict[str, Any])
async def analyze_search_intent(
    keywords: List[str] = Query(..., max_items=50),
    project: Project = Depends(get_owned_project),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyze search intent for a list of keywords.
    
    Classifies keywords by intent (informational, commercial, navigational, transactional)
    to guide content strategy and optimization.
    """
    
    keyword_service = KeywordResearchService(db)
    
    try:
        # Use AI to analyze search intent
        intent_analysis = await keyword_service.ai_agent.execute_task(
            task_type="search_intent_analysis",
            context={"keywords": keywords},
            prompt=f"""
            Analyze the search intent for these keywords: {', '.join(keywords)}
            
            Classify each keyword into one of these intent categories:
            - Informational: User seeking information or answers
            - Commercial: User researching products/services before purchase
            - Navigational: User looking for a specific website or page
            - Transactional: User ready to make a purchase or take action
            
            For each keyword, provide:
            1. Primary intent category
            2. Confidence score (1-10)
            3. Secondary intent (if applicable)
            4. Content type recommendation
            5. Optimization strategy
            
            Format as JSON with detailed analysis.
            """,
            output_format="json"
        )
        
        return {
            "keywords_analyzed": len(keywords),
            "intent_analysis": intent_analysis.get("analysis", []),
            "intent_distribution": intent_analysis.get("distribution", {}),
            "content_recommendations": intent_analysis.get("recommendations", [])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to analyze search intent: {str(e)}")




