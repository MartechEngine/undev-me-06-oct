"""
Advanced RAG Pipeline for Content Generation

This module implements a best-in-class RAG pipeline with sophisticated retrieval,
generation, and fact-checking capabilities for the Content Factory.
"""

import asyncio
import json
from app.core.logging import get_logger
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from enum import Enum

from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.models.project_memory import RAGSession, EmbeddingChunk, ContentLibraryItem
from app.services.project_memory_service import ProjectMemoryService
from app.services.vertex_ai_service import VertexAIService
from app.core.dependencies import get_db
from app.core.config import settings

logger = get_logger(__name__)


class ContentType(str, Enum):
    RESEARCH = "research"
    BLOG = "blog"
    COPY = "copy"
    LEGAL = "legal"
    INFOGRAPHIC = "infographic"


class GenerationRequest(BaseModel):
    project_id: int
    user_id: int
    content_type: ContentType
    prompt: str
    template_id: Optional[str] = None
    brand_voice: Optional[str] = "professional"
    target_audience: Optional[str] = None
    max_length: Optional[int] = None
    include_citations: bool = True
    fact_check: bool = True
    temperature: float = Field(default=0.4, ge=0.0, le=1.0)


class Citation(BaseModel):
    chunk_id: str
    source_id: str
    source_type: str
    content_snippet: str
    relevance_score: float
    page_number: Optional[int] = None
    url: Optional[str] = None


class GenerationResult(BaseModel):
    session_id: str
    content: str
    citations: List[Citation]
    fact_check_status: str
    metadata: Dict[str, Any]
    cost_credits: int
    generation_time_ms: int


class RAGPipeline:
    """
    Advanced RAG pipeline with multi-stage retrieval and generation.
    """
    
    def __init__(self):
        self.memory_service = ProjectMemoryService()
        self.vertex_ai = VertexAIService()
        
        # Content type specific configurations
        self.content_configs = {
            ContentType.RESEARCH: {
                "max_chunks": 15,
                "temperature": 0.3,
                "require_citations": True,
                "fact_check": True,
                "prompt_template": "research_brief"
            },
            ContentType.BLOG: {
                "max_chunks": 10,
                "temperature": 0.6,
                "require_citations": True,
                "fact_check": True,
                "prompt_template": "blog_post"
            },
            ContentType.COPY: {
                "max_chunks": 8,
                "temperature": 0.7,
                "require_citations": False,
                "fact_check": False,
                "prompt_template": "marketing_copy"
            },
            ContentType.LEGAL: {
                "max_chunks": 20,
                "temperature": 0.1,
                "require_citations": True,
                "fact_check": True,
                "prompt_template": "legal_document"
            },
            ContentType.INFOGRAPHIC: {
                "max_chunks": 12,
                "temperature": 0.5,
                "require_citations": True,
                "fact_check": True,
                "prompt_template": "infographic_content"
            }
        }
    
    async def generate_content(self, request: GenerationRequest, db: Session = None) -> GenerationResult:
        """
        Generate content using the RAG pipeline with retrieval and fact-checking.
        """
        if db is None:
            db = next(get_db())
        
        start_time = datetime.utcnow()
        
        # Create RAG session
        session = RAGSession(
            project_id=request.project_id,
            user_id=request.user_id,
            session_type=request.content_type.value,
            query_text=request.prompt,
            temperature=request.temperature,
            status="processing"
        )
        db.add(session)
        db.commit()
        
        try:
            # Stage 1: Query Enhancement
            enhanced_query = await self._enhance_query(request.prompt, request.content_type)
            
            # Stage 2: Multi-stage Retrieval
            retrieved_chunks = await self._multi_stage_retrieval(
                request.project_id, 
                enhanced_query, 
                request.content_type,
                db
            )
            
            # Stage 3: Content Generation
            generated_content, citations = await self._generate_with_context(
                request, 
                retrieved_chunks, 
                enhanced_query
            )
            
            # Stage 4: Fact Checking (if enabled)
            fact_check_status = "skipped"
            if request.fact_check and self.content_configs[request.content_type]["fact_check"]:
                fact_check_status = await self._fact_check_content(
                    generated_content, 
                    retrieved_chunks,
                    request.project_id
                )
            
            # Calculate costs and timing
            end_time = datetime.utcnow()
            generation_time_ms = int((end_time - start_time).total_seconds() * 1000)
            
            # Update session with results
            session.status = "completed"
            session.completed_at = end_time
            session.generated_content = generated_content
            session.citations = [citation.dict() for citation in citations]
            session.fact_check_status = fact_check_status
            session.retrieved_chunks = [
                {"chunk_id": chunk["chunk_id"], "similarity_score": chunk["similarity_score"]}
                for chunk in retrieved_chunks
            ]
            
            db.commit()
            
            result = GenerationResult(
                session_id=str(session.id),
                content=generated_content,
                citations=citations,
                fact_check_status=fact_check_status,
                metadata={
                    "content_type": request.content_type.value,
                    "chunks_retrieved": len(retrieved_chunks),
                    "enhanced_query": enhanced_query,
                    "brand_voice": request.brand_voice,
                    "target_audience": request.target_audience
                },
                cost_credits=session.total_cost_credits or 0,
                generation_time_ms=generation_time_ms
            )
            
            logger.info("Generated content", content_type=request.content_type.value, project_id=request.project_id)
            return result
            
        except Exception as e:
            logger.error("RAG generation failed", exc_info=e)
            session.status = "failed"
            session.error_message = str(e)
            db.commit()
            raise
    
    async def _enhance_query(self, original_query: str, content_type: ContentType) -> str:
        """
        Enhance the user query with content-type specific context and keywords.
        """
        enhancement_prompts = {
            ContentType.RESEARCH: f"""
            Enhance this research query to find comprehensive, factual information:
            Original: {original_query}
            
            Add relevant keywords for: market analysis, industry trends, competitive landscape, data sources, statistics.
            Return only the enhanced query.
            """,
            ContentType.BLOG: f"""
            Enhance this blog content query for engaging, informative content:
            Original: {original_query}
            
            Add keywords for: audience engagement, storytelling, examples, case studies, actionable insights.
            Return only the enhanced query.
            """,
            ContentType.COPY: f"""
            Enhance this marketing copy query for persuasive content:
            Original: {original_query}
            
            Add keywords for: benefits, features, value proposition, call-to-action, customer pain points.
            Return only the enhanced query.
            """,
            ContentType.LEGAL: f"""
            Enhance this legal content query for accurate, compliant information:
            Original: {original_query}
            
            Add keywords for: regulations, compliance, legal precedents, requirements, documentation.
            Return only the enhanced query.
            """,
            ContentType.INFOGRAPHIC: f"""
            Enhance this infographic query for visual, data-driven content:
            Original: {original_query}
            
            Add keywords for: statistics, data visualization, key metrics, trends, comparisons.
            Return only the enhanced query.
            """
        }
        
        try:
            enhanced = await self.vertex_ai.generate_text(
                prompt=enhancement_prompts[content_type],
                temperature=0.3,
                max_tokens=150
            )
            return enhanced.strip()
        except Exception as e:
            logger.warning("Query enhancement failed, using original query", exc_info=e)
            return original_query
    
    async def _multi_stage_retrieval(
        self, 
        project_id: int, 
        query: str, 
        content_type: ContentType,
        db: Session
    ) -> List[Dict[str, Any]]:
        """
        Multi-stage retrieval with content-type specific filtering and re-ranking.
        """
        config = self.content_configs[content_type]
        
        # Stage 1: Broad semantic search
        broad_results = await self.memory_service.semantic_search(
            project_id=project_id,
            query=query,
            limit=config["max_chunks"] * 2,
            similarity_threshold=0.6,
            rerank=False,
            db=db
        )
        
        # Stage 2: Content-type specific filtering
        filtered_results = self._filter_by_content_type(broad_results, content_type)
        
        # Stage 3: Re-ranking with Gemini
        if len(filtered_results) > config["max_chunks"]:
            reranked_results = await self.memory_service._rerank_chunks(
                query, 
                filtered_results, 
                config["max_chunks"]
            )
            return reranked_results[:config["max_chunks"]]
        
        return filtered_results
    
    def _filter_by_content_type(self, chunks: List[Dict[str, Any]], content_type: ContentType) -> List[Dict[str, Any]]:
        """
        Filter chunks based on content type preferences.
        """
        # Content type specific source preferences
        source_preferences = {
            ContentType.RESEARCH: ["crawl", "gsc", "keywords", "backlinks"],
            ContentType.BLOG: ["crawl", "library", "gsc"],
            ContentType.COPY: ["library", "crawl"],
            ContentType.LEGAL: ["library", "crawl"],
            ContentType.INFOGRAPHIC: ["psi", "gsc", "crawl", "keywords"]
        }
        
        preferred_sources = source_preferences.get(content_type, ["crawl", "library"])
        
        # Score chunks based on source preference and content quality
        scored_chunks = []
        for chunk in chunks:
            score = chunk["similarity_score"]
            
            # Boost preferred sources
            if chunk["source_type"] in preferred_sources:
                source_boost = 0.1 * (len(preferred_sources) - preferred_sources.index(chunk["source_type"]))
                score += source_boost
            
            # Boost chunks with good metadata
            metadata = chunk.get("metadata", {})
            if metadata.get("has_headings"):
                score += 0.05
            if metadata.get("section_type") == "heading_level_1":
                score += 0.03
            if chunk.get("token_count", 0) > 200:  # Substantial content
                score += 0.02
            
            chunk["adjusted_score"] = score
            scored_chunks.append(chunk)
        
        # Sort by adjusted score
        scored_chunks.sort(key=lambda x: x["adjusted_score"], reverse=True)
        return scored_chunks
    
    async def _generate_with_context(
        self, 
        request: GenerationRequest, 
        chunks: List[Dict[str, Any]], 
        enhanced_query: str
    ) -> Tuple[str, List[Citation]]:
        """
        Generate content using retrieved context with citations.
        """
        config = self.content_configs[request.content_type]
        
        # Build context from chunks
        context_sections = []
        citations = []
        
        for i, chunk in enumerate(chunks):
            context_sections.append(f"[Source {i+1}] {chunk['content']}")
            
            citations.append(Citation(
                chunk_id=chunk["chunk_id"],
                source_id=chunk["source_id"],
                source_type=chunk["source_type"],
                content_snippet=chunk["content"][:200] + "...",
                relevance_score=chunk.get("adjusted_score", chunk["similarity_score"]),
                url=chunk.get("metadata", {}).get("url")
            ))
        
        context = "\n\n".join(context_sections)
        
        # Generate content with template
        generation_prompt = self._build_generation_prompt(
            request, 
            enhanced_query, 
            context, 
            config
        )
        
        generated_content = await self.vertex_ai.generate_text(
            prompt=generation_prompt,
            temperature=request.temperature,
            max_tokens=request.max_length or 2000
        )
        
        return generated_content, citations
    
    def _build_generation_prompt(
        self, 
        request: GenerationRequest, 
        query: str, 
        context: str, 
        config: Dict[str, Any]
    ) -> str:
        """
        Build content-type specific generation prompt.
        """
        base_prompt = f"""
        Generate {request.content_type.value} content based on the following:

        Query: {query}
        Brand Voice: {request.brand_voice}
        Target Audience: {request.target_audience or "General"}

        Context Information:
        {context}

        Requirements:
        """
        
        if request.content_type == ContentType.RESEARCH:
            base_prompt += """
            - Create a comprehensive research brief
            - Include key findings and insights
            - Cite sources using [Source X] format
            - Provide actionable recommendations
            - Structure with clear headings
            """
        elif request.content_type == ContentType.BLOG:
            base_prompt += """
            - Write an engaging blog post
            - Include compelling introduction and conclusion
            - Use storytelling and examples
            - Cite sources naturally in the text
            - Optimize for readability and engagement
            """
        elif request.content_type == ContentType.COPY:
            base_prompt += """
            - Create persuasive marketing copy
            - Focus on benefits and value proposition
            - Include clear call-to-action
            - Match the specified brand voice
            - Optimize for conversion
            """
        elif request.content_type == ContentType.LEGAL:
            base_prompt += """
            - Create accurate legal content
            - Use precise legal language
            - Include relevant regulations and requirements
            - Cite all sources and precedents
            - Ensure compliance focus
            """
        elif request.content_type == ContentType.INFOGRAPHIC:
            base_prompt += """
            - Create content for data visualization
            - Focus on key statistics and metrics
            - Structure for visual presentation
            - Include data points and comparisons
            - Optimize for infographic format
            """
        
        if config["require_citations"]:
            base_prompt += "\n- Include citations using [Source X] format where appropriate"
        
        return base_prompt
    
    async def _fact_check_content(
        self, 
        content: str, 
        chunks: List[Dict[str, Any]], 
        project_id: int
    ) -> str:
        """
        Fact-check generated content against retrieved sources.
        """
        try:
            fact_check_prompt = f"""
            Fact-check the following content against the provided sources.
            
            Content to check:
            {content}
            
            Sources:
            {json.dumps([chunk['content'][:300] for chunk in chunks[:5]], indent=2)}
            
            Return one of: "passed", "failed", "partial"
            If failed or partial, briefly explain the issues.
            """
            
            result = await self.vertex_ai.generate_text(
                prompt=fact_check_prompt,
                temperature=0.1,
                max_tokens=200
            )
            
            return result.strip().lower()
            
        except Exception as e:
            logger.warning("Fact-checking failed", exc_info=e)
            return "error"
    
    async def get_session_history(
        self, 
        project_id: int, 
        user_id: Optional[int] = None, 
        content_type: Optional[ContentType] = None,
        limit: int = 50,
        db: Session = None
    ) -> List[Dict[str, Any]]:
        """
        Get RAG session history for a project.
        """
        if db is None:
            db = next(get_db())
        
        query = db.query(RAGSession).filter(RAGSession.project_id == project_id)
        
        if user_id:
            query = query.filter(RAGSession.user_id == user_id)
        
        if content_type:
            query = query.filter(RAGSession.session_type == content_type.value)
        
        sessions = query.order_by(RAGSession.created_at.desc()).limit(limit).all()
        
        return [
            {
                "session_id": str(session.id),
                "content_type": session.session_type,
                "query": session.query_text,
                "status": session.status,
                "created_at": session.created_at.isoformat(),
                "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                "cost_credits": session.total_cost_credits or 0,
                "fact_check_status": session.fact_check_status
            }
            for session in sessions
        ]




