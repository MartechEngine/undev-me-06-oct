"""
Keyword Research Service

Enhanced keyword research with content gap analysis, topic ideas, and keyword management.
Provides AI-powered keyword discovery, competitive analysis, and content planning.
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
import asyncio
import json
from app.core.logging import get_logger

from app.models.project import Project
from app.models.crawl_results import CrawlResult
from app.models.rank_tracker import TrackedKeyword, RankingHistory
from app.services.external_api_gateway import ExternalAPIGateway
from app.services.project_memory_service import ProjectMemoryService
from app.services.rag_pipeline import RAGPipeline
from app.services.ai_agent_service import AIAgentService

logger = get_logger(__name__)


class KeywordResearchService:
    """
    Enhanced keyword research service with AI-powered analysis.
    
    Provides content gap analysis, topic idea generation, keyword clustering,
    and competitive keyword intelligence for SEO strategy.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.api_gateway = ExternalAPIGateway()
        self.project_memory = ProjectMemoryService(db)
        self.rag_pipeline = RAGPipeline(db)
        self.ai_agent = AIAgentService(db)
    
    # Content Gap Analysis
    
    async def analyze_content_gaps(
        self,
        project_id: int,
        user_id: int,
        competitor_domains: Optional[List[str]] = None,
        target_topics: Optional[List[str]] = None,
        analysis_depth: str = "standard"
    ) -> Dict[str, Any]:
        """
        Analyze content gaps by comparing existing content vs competitor keywords.
        
        Uses AI to identify missing topics, keyword opportunities, and content themes
        that competitors rank for but the target site doesn't cover.
        """
        
        # Get existing content from crawl results
        existing_content = await self._get_existing_content(project_id)
        
        # Get competitor keyword data
        if not competitor_domains:
            competitor_domains = await self._identify_top_competitors(project_id)
        
        competitor_keywords = await self._get_competitor_keywords(competitor_domains, target_topics)
        
        # Analyze content gaps using AI
        gap_analysis = await self._perform_ai_gap_analysis(
            existing_content, competitor_keywords, target_topics, analysis_depth
        )
        
        # Generate keyword opportunities
        keyword_opportunities = await self._generate_keyword_opportunities(
            gap_analysis["content_gaps"], project_id
        )
        
        # Create content recommendations
        content_recommendations = await self._generate_content_recommendations(
            gap_analysis, keyword_opportunities, project_id
        )
        
        return {
            "project_id": project_id,
            "analysis_date": datetime.now(timezone.utc).isoformat(),
            "competitor_domains": competitor_domains,
            "existing_content_pages": len(existing_content),
            "competitor_keywords_analyzed": len(competitor_keywords),
            "content_gaps": gap_analysis["content_gaps"],
            "topic_gaps": gap_analysis["topic_gaps"],
            "keyword_opportunities": keyword_opportunities,
            "content_recommendations": content_recommendations,
            "gap_score": gap_analysis["gap_score"],
            "priority_areas": gap_analysis["priority_areas"]
        }
    
    async def _get_existing_content(self, project_id: int) -> List[Dict[str, Any]]:
        """Get existing content from crawl results."""
        
        crawl_results = self.db.query(CrawlResult).filter(
            CrawlResult.project_id == project_id
        ).all()
        
        content_pages = []
        for result in crawl_results:
            if result.page_content:
                content_pages.append({
                    "url": result.url,
                    "title": result.title,
                    "content": result.page_content[:2000],  # Truncate for analysis
                    "word_count": len(result.page_content.split()) if result.page_content else 0,
                    "meta_description": result.meta_description,
                    "h1": result.h1_tags[0] if result.h1_tags else None,
                    "crawl_date": result.crawled_at.isoformat()
                })
        
        return content_pages
    
    async def _identify_top_competitors(self, project_id: int) -> List[str]:
        """Identify top competitors from existing ranking data."""
        
        # Get competitor domains from ranking history
        ranking_data = self.db.query(RankingHistory).join(TrackedKeyword).filter(
            TrackedKeyword.project_id == project_id
        ).all()
        
        competitor_counts = {}
        for ranking in ranking_data:
            if ranking.competitor_positions:
                for domain in ranking.competitor_positions.keys():
                    competitor_counts[domain] = competitor_counts.get(domain, 0) + 1
        
        # Return top 5 competitors by frequency
        top_competitors = sorted(competitor_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        return [domain for domain, count in top_competitors]
    
    async def _get_competitor_keywords(
        self, 
        competitor_domains: List[str], 
        target_topics: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Get keyword data for competitor domains."""
        
        all_keywords = []
        
        for domain in competitor_domains:
            try:
                # Get competitor keywords from external API
                keywords = await self.api_gateway.get_domain_keywords(
                    domain=domain,
                    limit=500,
                    min_position=1,
                    max_position=50
                )
                
                # Filter by target topics if specified
                if target_topics:
                    filtered_keywords = []
                    for keyword in keywords:
                        keyword_text = keyword.get("keyword", "").lower()
                        if any(topic.lower() in keyword_text for topic in target_topics):
                            filtered_keywords.append(keyword)
                    keywords = filtered_keywords
                
                # Add domain context
                for keyword in keywords:
                    keyword["competitor_domain"] = domain
                
                all_keywords.extend(keywords)
                
            except Exception as e:
                logger.error("Failed to get keywords for domain", domain=domain, exc_info=e)
        
        return all_keywords
    
    async def _perform_ai_gap_analysis(
        self,
        existing_content: List[Dict[str, Any]],
        competitor_keywords: List[Dict[str, Any]],
        target_topics: Optional[List[str]],
        analysis_depth: str
    ) -> Dict[str, Any]:
        """Use AI to analyze content gaps and opportunities."""
        
        # Prepare context for AI analysis
        analysis_context = {
            "existing_content_summary": self._summarize_existing_content(existing_content),
            "competitor_keyword_themes": self._extract_keyword_themes(competitor_keywords),
            "target_topics": target_topics or [],
            "analysis_depth": analysis_depth
        }
        
        # Generate AI analysis prompt
        prompt = f"""
        Analyze the content gap between our existing content and competitor keyword opportunities.
        
        Our Existing Content:
        - {len(existing_content)} pages analyzed
        - Main topics: {', '.join(analysis_context['existing_content_summary']['main_topics'])}
        - Content types: {', '.join(analysis_context['existing_content_summary']['content_types'])}
        
        Competitor Keywords ({len(competitor_keywords)} analyzed):
        - Top themes: {', '.join(analysis_context['competitor_keyword_themes'][:10])}
        - Search volume range: {self._get_search_volume_range(competitor_keywords)}
        
        Target Focus Areas: {', '.join(target_topics) if target_topics else 'All relevant topics'}
        
        Provide a comprehensive content gap analysis including:
        1. Content gaps: Topics competitors rank for that we don't cover
        2. Topic gaps: Specific subject areas missing from our content
        3. Keyword opportunities: High-value keywords we should target
        4. Priority areas: Most important gaps to address first
        5. Gap score: Overall assessment (1-100) of content coverage
        
        Format as JSON with detailed explanations and actionable insights.
        """
        
        # Get AI analysis
        ai_response = await self.ai_agent.execute_task(
            task_type="content_gap_analysis",
            context=analysis_context,
            prompt=prompt,
            output_format="json"
        )
        
        return ai_response.get("analysis", {})
    
    # Topic Ideas Generation
    
    async def generate_topic_ideas(
        self,
        project_id: int,
        user_id: int,
        seed_keywords: List[str],
        target_audience: Optional[str] = None,
        content_type: Optional[str] = None,
        industry: Optional[str] = None,
        idea_count: int = 50
    ) -> Dict[str, Any]:
        """
        Generate AI-powered topic ideas based on seed keywords and context.
        
        Uses project memory, competitor analysis, and trending data to suggest
        relevant content topics with SEO potential.
        """
        
        # Get project context from memory
        project_context = await self.project_memory.get_project_context(project_id)
        
        # Analyze seed keywords for search data
        keyword_data = await self._analyze_seed_keywords(seed_keywords)
        
        # Get trending topics in industry
        trending_topics = await self._get_trending_topics(industry, seed_keywords)
        
        # Generate AI-powered topic ideas
        topic_ideas = await self._generate_ai_topic_ideas(
            seed_keywords, keyword_data, trending_topics, project_context,
            target_audience, content_type, idea_count
        )
        
        # Score and prioritize topics
        scored_topics = await self._score_topic_ideas(topic_ideas, project_id)
        
        # Group topics by theme
        topic_clusters = await self._cluster_topics_by_theme(scored_topics)
        
        return {
            "project_id": project_id,
            "seed_keywords": seed_keywords,
            "target_audience": target_audience,
            "content_type": content_type,
            "industry": industry,
            "generated_date": datetime.now(timezone.utc).isoformat(),
            "topic_ideas": scored_topics,
            "topic_clusters": topic_clusters,
            "trending_topics": trending_topics,
            "keyword_insights": keyword_data,
            "total_ideas": len(scored_topics)
        }
    
    async def _analyze_seed_keywords(self, seed_keywords: List[str]) -> Dict[str, Any]:
        """Analyze seed keywords for search volume and related terms."""
        
        keyword_analysis = {}
        
        for keyword in seed_keywords:
            try:
                # Get keyword metrics
                metrics = await self.api_gateway.get_keyword_metrics(keyword)
                
                # Get related keywords
                related = await self.api_gateway.get_related_keywords(keyword, limit=20)
                
                keyword_analysis[keyword] = {
                    "search_volume": metrics.get("search_volume", 0),
                    "cpc": metrics.get("cpc", 0),
                    "competition": metrics.get("competition", 0),
                    "trend": metrics.get("trend", []),
                    "related_keywords": related,
                    "difficulty": metrics.get("difficulty", 0)
                }
                
            except Exception as e:
                logger.error("Failed to analyze keyword", keyword=keyword, exc_info=e)
                keyword_analysis[keyword] = {"error": str(e)}
        
        return keyword_analysis
    
    async def _get_trending_topics(self, industry: Optional[str], seed_keywords: List[str]) -> List[Dict[str, Any]]:
        """Get trending topics relevant to industry and keywords."""
        
        try:
            # Use external API to get trending topics
            trending = await self.api_gateway.get_trending_topics(
                industry=industry,
                keywords=seed_keywords,
                timeframe="30d"
            )
            
            return trending
            
        except Exception as e:
            logger.error("Failed to get trending topics", exc_info=e)
            return []
    
    async def _generate_ai_topic_ideas(
        self,
        seed_keywords: List[str],
        keyword_data: Dict[str, Any],
        trending_topics: List[Dict[str, Any]],
        project_context: Dict[str, Any],
        target_audience: Optional[str],
        content_type: Optional[str],
        idea_count: int
    ) -> List[Dict[str, Any]]:
        """Generate topic ideas using AI."""
        
        # Prepare context for AI
        context = {
            "seed_keywords": seed_keywords,
            "keyword_metrics": keyword_data,
            "trending_topics": trending_topics[:10],  # Top 10 trends
            "project_context": project_context,
            "target_audience": target_audience,
            "content_type": content_type
        }
        
        prompt = f"""
        Generate {idea_count} creative and SEO-optimized topic ideas based on the provided context.
        
        Seed Keywords: {', '.join(seed_keywords)}
        Target Audience: {target_audience or 'General audience'}
        Content Type: {content_type or 'Any content type'}
        
        Consider:
        - Search volume and keyword difficulty
        - Trending topics and current interest
        - User intent and content gaps
        - Seasonal relevance and evergreen potential
        - Question-based and how-to topics
        - Comparison and review opportunities
        
        For each topic idea, provide:
        1. Topic title
        2. Target keyword(s)
        3. Content angle/approach
        4. User intent (informational, commercial, navigational)
        5. Estimated difficulty (1-10)
        6. Content format suggestion
        7. Key points to cover
        
        Format as JSON array with detailed topic objects.
        """
        
        ai_response = await self.ai_agent.execute_task(
            task_type="topic_generation",
            context=context,
            prompt=prompt,
            output_format="json"
        )
        
        return ai_response.get("topic_ideas", [])
    
    # Keyword Manager
    
    async def create_keyword_list(
        self,
        project_id: int,
        user_id: int,
        list_name: str,
        keywords: List[str],
        description: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create a new keyword list for organization and tracking."""
        
        # Analyze keywords for metrics
        keyword_metrics = await self._batch_analyze_keywords(keywords)
        
        # Create keyword list record
        keyword_list = {
            "id": self._generate_list_id(),
            "project_id": project_id,
            "name": list_name,
            "description": description,
            "tags": tags or [],
            "keywords": keyword_metrics,
            "created_by": user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "keyword_count": len(keywords),
            "total_search_volume": sum(k.get("search_volume", 0) for k in keyword_metrics),
            "avg_difficulty": sum(k.get("difficulty", 0) for k in keyword_metrics) / len(keyword_metrics) if keyword_metrics else 0
        }
        
        # Store in project memory for persistence
        await self.project_memory.ingest_content(
            project_id=project_id,
            content=json.dumps(keyword_list),
            content_type="keyword_list",
            source_url=f"keyword_list_{keyword_list['id']}",
            metadata={
                "list_name": list_name,
                "keyword_count": len(keywords),
                "tags": tags or []
            }
        )
        
        return keyword_list
    
    async def get_keyword_lists(
        self,
        project_id: int,
        tags: Optional[List[str]] = None,
        search: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get keyword lists for a project with filtering."""
        
        # Search project memory for keyword lists
        search_results = await self.project_memory.semantic_search(
            project_id=project_id,
            query=search or "keyword list",
            content_types=["keyword_list"],
            limit=50
        )
        
        keyword_lists = []
        for result in search_results["results"]:
            try:
                list_data = json.loads(result["content"])
                
                # Filter by tags if specified
                if tags and not any(tag in list_data.get("tags", []) for tag in tags):
                    continue
                
                keyword_lists.append(list_data)
                
            except json.JSONDecodeError:
                continue
        
        return keyword_lists
    
    async def analyze_keyword_clusters(
        self,
        project_id: int,
        keywords: List[str],
        cluster_method: str = "semantic"
    ) -> Dict[str, Any]:
        """Analyze and cluster keywords by semantic similarity or search intent."""
        
        # Get keyword metrics
        keyword_data = await self._batch_analyze_keywords(keywords)
        
        # Perform clustering based on method
        if cluster_method == "semantic":
            clusters = await self._semantic_keyword_clustering(keyword_data)
        elif cluster_method == "intent":
            clusters = await self._intent_based_clustering(keyword_data)
        else:
            clusters = await self._volume_based_clustering(keyword_data)
        
        # Generate cluster insights
        cluster_insights = await self._generate_cluster_insights(clusters)
        
        return {
            "project_id": project_id,
            "total_keywords": len(keywords),
            "cluster_method": cluster_method,
            "clusters": clusters,
            "insights": cluster_insights,
            "analysis_date": datetime.now(timezone.utc).isoformat()
        }
    
    # Utility Methods
    
    async def _batch_analyze_keywords(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """Analyze multiple keywords in batch for efficiency."""
        
        keyword_metrics = []
        
        # Process in batches to avoid API limits
        batch_size = 50
        for i in range(0, len(keywords), batch_size):
            batch = keywords[i:i + batch_size]
            
            try:
                # Get batch metrics from external API
                batch_metrics = await self.api_gateway.get_batch_keyword_metrics(batch)
                keyword_metrics.extend(batch_metrics)
                
            except Exception as e:
                logger.error("Failed to analyze keyword batch", exc_info=e)
                # Add placeholder data for failed batch
                for keyword in batch:
                    keyword_metrics.append({
                        "keyword": keyword,
                        "search_volume": 0,
                        "difficulty": 0,
                        "cpc": 0,
                        "competition": 0,
                        "error": str(e)
                    })
        
        return keyword_metrics
    
    def _summarize_existing_content(self, content_pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize existing content for gap analysis."""
        
        if not content_pages:
            return {"main_topics": [], "content_types": [], "total_words": 0}
        
        # Extract main topics from titles and content
        all_text = " ".join([
            f"{page.get('title', '')} {page.get('content', '')}" 
            for page in content_pages
        ])
        
        # Simple topic extraction (could be enhanced with NLP)
        words = all_text.lower().split()
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Skip short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        main_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:20]
        
        return {
            "main_topics": [topic[0] for topic in main_topics],
            "content_types": ["blog", "page", "article"],  # Could be enhanced
            "total_words": sum(page.get("word_count", 0) for page in content_pages),
            "page_count": len(content_pages)
        }
    
    def _extract_keyword_themes(self, competitor_keywords: List[Dict[str, Any]]) -> List[str]:
        """Extract main themes from competitor keywords."""
        
        # Group keywords by common terms
        theme_counts = {}
        
        for keyword_data in competitor_keywords:
            keyword = keyword_data.get("keyword", "")
            words = keyword.lower().split()
            
            for word in words:
                if len(word) > 3:  # Skip short words
                    theme_counts[word] = theme_counts.get(word, 0) + 1
        
        # Return top themes
        top_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)
        return [theme[0] for theme in top_themes[:20]]
    
    def _get_search_volume_range(self, keywords: List[Dict[str, Any]]) -> str:
        """Get search volume range for keyword set."""
        
        volumes = [k.get("search_volume", 0) for k in keywords if k.get("search_volume")]
        
        if not volumes:
            return "No data"
        
        min_vol = min(volumes)
        max_vol = max(volumes)
        avg_vol = sum(volumes) / len(volumes)
        
        return f"{min_vol:,} - {max_vol:,} (avg: {avg_vol:,.0f})"
    
    def _generate_list_id(self) -> str:
        """Generate unique ID for keyword list."""
        import uuid
        return str(uuid.uuid4())[:8]




