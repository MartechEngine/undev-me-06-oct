"""
AI Writer Service

Core service for the AI Writer Studio with three-panel layout,
RAG integration, live scoring, and comprehensive content creation workflow.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from pydantic import BaseModel
import time
import uuid
import re

from app.core.config import settings
from app.core.logging import get_logger
from app.models.ai_writer_studio import WritingSession, ContentType, ContentStatus
from app.crud import ai_writer_studio as writer_crud
from app.crud import project_memory as memory_crud
from app.services.ai_assistant_service import AIAssistantService

logger = get_logger(__name__)


class AIAssistanceResult(BaseModel):
    """Result from AI assistance request."""
    interaction_id: uuid.UUID
    response_content: str
    suggestions: Optional[List[str]] = None
    research_sources: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[float] = None
    response_time_ms: int
    tokens_used: int


class ContentScoreResult(BaseModel):
    """Result from content scoring."""
    overall_score: float
    score_breakdown: Dict[str, float]
    recommendations: List[str]
    word_count: int
    reading_time_minutes: float
    readability_grade: Optional[str] = None


class AIWriterService:
    """Service for AI Writer Studio functionality."""
    
    def __init__(self, db: Session):
        self.db = db
        self.ai_assistant = AIAssistantService(db)
        
    async def create_session(
        self,
        user_id: int,
        title: str,
        content_type: ContentType,
        project_id: Optional[int] = None,
        template_id: Optional[uuid.UUID] = None,
        brief_content: Optional[str] = None,
        target_audience: Optional[str] = None
    ) -> WritingSession:
        """
        Create a new writing session with optional template initialization.
        """
        try:
            # Initialize content from template if provided
            main_content = None
            notes_content = None
            
            if template_id:
                template = self.db.query(writer_crud.ContentTemplate).filter(
                    writer_crud.ContentTemplate.id == template_id
                ).first()
                
                if template:
                    brief_content = brief_content or template.brief_template
                    main_content = template.main_template
                    notes_content = template.notes_template
                    writer_crud.increment_template_usage(self.db, template_id)
            
            # Create the session
            session = writer_crud.create_session(
                db=self.db,
                user_id=user_id,
                title=title,
                content_type=content_type.value,
                project_id=project_id,
                brief_content=brief_content,
                main_content=main_content,
                notes_content=notes_content
            )
            
            # Create initial version
            writer_crud.create_version(
                db=self.db,
                session_id=session.id,
                version_number=1,
                brief_content=brief_content,
                main_content=main_content,
                notes_content=notes_content,
                version_label="Initial version",
                change_description="Session created"
            )
            
            logger.info(f"Created writing session: {session.id}")
            return session
            
        except Exception as e:
            logger.error(f"Failed to create writing session: {str(e)}")
            raise
    
    async def update_session(
        self,
        session_id: uuid.UUID,
        update_data: Dict[str, Any]
    ) -> WritingSession:
        """
        Update a writing session and create a new version if content changed.
        """
        try:
            # Get current session
            session = self.db.query(WritingSession).filter(
                WritingSession.id == session_id
            ).first()
            
            if not session:
                raise ValueError("Session not found")
            
            # Check if content changed significantly
            content_changed = any(
                field in update_data and update_data[field] != getattr(session, field)
                for field in ['brief_content', 'main_content', 'notes_content']
            )
            
            # Update session
            updated_session = writer_crud.update_session(
                db=self.db,
                session_id=session_id,
                update_data=update_data
            )
            
            # Create new version if content changed
            if content_changed:
                latest_version = self.db.query(writer_crud.ContentVersion).filter(
                    writer_crud.ContentVersion.session_id == session_id
                ).order_by(writer_crud.ContentVersion.version_number.desc()).first()
                
                next_version = (latest_version.version_number + 1) if latest_version else 1
                
                writer_crud.create_version(
                    db=self.db,
                    session_id=session_id,
                    version_number=next_version,
                    brief_content=updated_session.brief_content,
                    main_content=updated_session.main_content,
                    notes_content=updated_session.notes_content,
                    change_description="Content updated"
                )
            
            return updated_session
            
        except Exception as e:
            logger.error(f"Failed to update writing session: {str(e)}")
            raise
    
    async def get_ai_assistance(
        self,
        session_id: uuid.UUID,
        interaction_type: str,
        panel_context: str,
        user_prompt: str,
        current_content: Optional[str] = None,
        target_length: Optional[int] = None,
        tone: Optional[str] = None,
        audience: Optional[str] = None
    ) -> AIAssistanceResult:
        """
        Get AI assistance with RAG integration for content creation.
        """
        start_time = time.time()
        
        try:
            # Get session for context
            session = self.db.query(WritingSession).filter(
                WritingSession.id == session_id
            ).first()
            
            if not session:
                raise ValueError("Session not found")
            
            # Prepare context for AI
            context_prompt = self._build_context_prompt(
                session=session,
                panel_context=panel_context,
                user_prompt=user_prompt,
                current_content=current_content,
                target_length=target_length,
                tone=tone,
                audience=audience
            )
            
            # Get project memory context if available
            project_memory_context = None
            if session.project_id:
                project_memory_context = await self._get_project_memory_context(
                    project_id=session.project_id,
                    query=user_prompt,
                    content_type=session.content_type
                )
            
            # Generate AI response
            ai_response = await self._generate_ai_assistance(
                interaction_type=interaction_type,
                context_prompt=context_prompt,
                project_memory=project_memory_context,
                session=session
            )
            
            # Calculate processing time
            processing_time = int((time.time() - start_time) * 1000)
            
            # Create interaction record
            interaction = writer_crud.create_ai_interaction(
                db=self.db,
                session_id=session_id,
                interaction_type=interaction_type,
                user_prompt=user_prompt,
                ai_response=ai_response.get("content", ""),
                panel_context=panel_context,
                rag_sources_used=project_memory_context,
                response_time_ms=processing_time,
                tokens_used=ai_response.get("tokens_used", 0),
                model_used=ai_response.get("model_used", "gpt-4")
            )
            
            # Update session AI interaction counts
            if interaction_type == "suggestion":
                session.ai_suggestions_count += 1
            elif interaction_type == "rewrite":
                session.ai_rewrites_count += 1
            self.db.commit()
            
            return AIAssistanceResult(
                interaction_id=interaction.id,
                response_content=ai_response.get("content", ""),
                suggestions=ai_response.get("suggestions", []),
                research_sources=ai_response.get("research_sources", []),
                confidence_score=ai_response.get("confidence_score"),
                response_time_ms=processing_time,
                tokens_used=ai_response.get("tokens_used", 0)
            )
            
        except Exception as e:
            logger.error(f"Failed to get AI assistance: {str(e)}")
            raise
    
    async def score_content(
        self,
        session_id: uuid.UUID,
        content: str,
        content_type: ContentType,
        target_audience: Optional[str] = None,
        seo_keywords: Optional[List[str]] = None
    ) -> ContentScoreResult:
        """
        Score content and provide recommendations.
        """
        try:
            # Calculate basic metrics
            word_count = len(content.split())
            reading_time = word_count / 200.0  # Average reading speed
            
            # Calculate various scores
            readability_score = self._calculate_readability_score(content)
            seo_score = self._calculate_seo_score(content, seo_keywords or [])
            engagement_score = self._calculate_engagement_score(content, content_type)
            clarity_score = self._calculate_clarity_score(content)
            tone_score = self._calculate_tone_score(content, target_audience)
            
            # Calculate overall score (weighted average)
            overall_score = (
                readability_score * 0.25 +
                seo_score * 0.20 +
                engagement_score * 0.25 +
                clarity_score * 0.15 +
                tone_score * 0.15
            )
            
            score_breakdown = {
                "readability": readability_score,
                "seo": seo_score,
                "engagement": engagement_score,
                "clarity": clarity_score,
                "tone": tone_score
            }
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                content, score_breakdown, content_type, target_audience
            )
            
            # Save score history
            writer_crud.create_score_history(
                db=self.db,
                session_id=session_id,
                overall_score=overall_score,
                score_breakdown=score_breakdown,
                word_count=word_count,
                content_type=content_type.value,
                readability_score=readability_score,
                seo_score=seo_score,
                engagement_score=engagement_score,
                clarity_score=clarity_score,
                tone_score=tone_score,
                scoring_model="ai_writer_v1"
            )
            
            # Update session score
            writer_crud.update_session(
                db=self.db,
                session_id=session_id,
                update_data={
                    "current_score": overall_score,
                    "score_breakdown": score_breakdown
                }
            )
            
            return ContentScoreResult(
                overall_score=overall_score,
                score_breakdown=score_breakdown,
                recommendations=recommendations,
                word_count=word_count,
                reading_time_minutes=reading_time,
                readability_grade=self._get_readability_grade(readability_score)
            )
            
        except Exception as e:
            logger.error(f"Failed to score content: {str(e)}")
            raise
    
    def _build_context_prompt(
        self,
        session: WritingSession,
        panel_context: str,
        user_prompt: str,
        current_content: Optional[str] = None,
        target_length: Optional[int] = None,
        tone: Optional[str] = None,
        audience: Optional[str] = None
    ) -> str:
        """Build comprehensive context prompt for AI assistance."""
        context_parts = [
            f"Content Type: {session.content_type}",
            f"Session Title: {session.title}",
            f"Panel Context: {panel_context}",
            f"User Request: {user_prompt}"
        ]
        
        if session.brief_content:
            context_parts.append(f"Brief/Outline: {session.brief_content}")
        
        if current_content:
            context_parts.append(f"Current Content: {current_content}")
        
        if target_length:
            context_parts.append(f"Target Length: {target_length} words")
        
        if tone:
            context_parts.append(f"Desired Tone: {tone}")
        
        if audience:
            context_parts.append(f"Target Audience: {audience}")
        
        return "\n\n".join(context_parts)
    
    async def _get_project_memory_context(
        self,
        project_id: int,
        query: str,
        content_type: str,
        limit: int = 3
    ) -> Optional[Dict[str, Any]]:
        """Get relevant project memory for RAG integration."""
        try:
            memory_chunks = memory_crud.search_project_memory(
                db=self.db,
                project_id=project_id,
                query=query,
                limit=limit
            )
            
            if not memory_chunks:
                return None
            
            return {
                "chunks": [
                    {
                        "content": chunk.content,
                        "source_type": chunk.source_type,
                        "source_id": chunk.source_id,
                        "similarity_score": getattr(chunk, 'similarity_score', 0.0)
                    }
                    for chunk in memory_chunks
                ],
                "query": query,
                "content_type": content_type
            }
            
        except Exception as e:
            logger.warning(f"Failed to get project memory context: {str(e)}")
            return None
    
    async def _generate_ai_assistance(
        self,
        interaction_type: str,
        context_prompt: str,
        project_memory: Optional[Dict[str, Any]],
        session: WritingSession
    ) -> Dict[str, Any]:
        """Generate AI assistance response (mock implementation)."""
        # Mock AI response for development
        if settings.DEV_MODE:
            return self._generate_mock_assistance(
                interaction_type, context_prompt, project_memory, session
            )
        
        # In production, integrate with actual AI service
        return self._generate_mock_assistance(
            interaction_type, context_prompt, project_memory, session
        )
    
    def _generate_mock_assistance(
        self,
        interaction_type: str,
        context_prompt: str,
        project_memory: Optional[Dict[str, Any]],
        session: WritingSession
    ) -> Dict[str, Any]:
        """Generate mock AI assistance for development."""
        base_content = f"AI assistance for {interaction_type} request"
        
        if interaction_type == "suggestion":
            content = f"Here are some suggestions for your {session.content_type}:\n\n1. Consider adding more specific examples\n2. Improve the opening hook\n3. Add a stronger call-to-action"
            suggestions = [
                "Add more specific examples",
                "Improve the opening hook",
                "Add a stronger call-to-action"
            ]
        elif interaction_type == "rewrite":
            content = "Here's a rewritten version of your content with improved clarity and engagement..."
            suggestions = []
        elif interaction_type == "research":
            content = "Based on available research, here are key points to consider..."
            suggestions = []
        else:
            content = base_content
            suggestions = []
        
        research_sources = []
        if project_memory and project_memory.get("chunks"):
            research_sources = [
                {
                    "source_type": chunk["source_type"],
                    "source_id": chunk["source_id"],
                    "relevance": chunk.get("similarity_score", 0.0)
                }
                for chunk in project_memory["chunks"]
            ]
        
        return {
            "content": content,
            "suggestions": suggestions,
            "research_sources": research_sources,
            "confidence_score": 0.85,
            "tokens_used": len(content.split()) * 1.3,  # Rough estimate
            "model_used": "gpt-4"
        }
    
    def _calculate_readability_score(self, content: str) -> float:
        """Calculate readability score (simplified Flesch Reading Ease)."""
        if not content.strip():
            return 0.0
        
        # Count sentences and words
        sentences = len(re.split(r'[.!?]+', content))
        words = len(content.split())
        
        if sentences == 0 or words == 0:
            return 0.0
        
        # Simplified readability calculation
        avg_sentence_length = words / sentences
        
        # Score based on average sentence length (lower is better)
        if avg_sentence_length <= 15:
            return 90.0
        elif avg_sentence_length <= 20:
            return 75.0
        elif avg_sentence_length <= 25:
            return 60.0
        else:
            return 40.0
    
    def _calculate_seo_score(self, content: str, keywords: List[str]) -> float:
        """Calculate SEO score based on keyword usage."""
        if not keywords:
            return 70.0  # Neutral score if no keywords provided
        
        content_lower = content.lower()
        keyword_scores = []
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            occurrences = content_lower.count(keyword_lower)
            word_count = len(content.split())
            
            if word_count > 0:
                density = (occurrences / word_count) * 100
                # Optimal keyword density is 1-3%
                if 1 <= density <= 3:
                    keyword_scores.append(100.0)
                elif 0.5 <= density < 1 or 3 < density <= 5:
                    keyword_scores.append(75.0)
                elif density > 0:
                    keyword_scores.append(50.0)
                else:
                    keyword_scores.append(0.0)
        
        return sum(keyword_scores) / len(keyword_scores) if keyword_scores else 0.0
    
    def _calculate_engagement_score(self, content: str, content_type: ContentType) -> float:
        """Calculate engagement score based on content structure."""
        if not content.strip():
            return 0.0
        
        score = 50.0  # Base score
        
        # Check for engaging elements
        if '?' in content:  # Questions engage readers
            score += 10
        
        if any(word in content.lower() for word in ['you', 'your', 'we', 'us']):
            score += 10  # Personal pronouns increase engagement
        
        # Check paragraph structure
        paragraphs = content.split('\n\n')
        if len(paragraphs) > 1:
            score += 10  # Multiple paragraphs improve readability
        
        # Content type specific adjustments
        if content_type == ContentType.SOCIAL_POST:
            if len(content) <= 280:  # Twitter-like length
                score += 10
        elif content_type == ContentType.BLOG_POST:
            if 300 <= len(content.split()) <= 2000:  # Optimal blog length
                score += 10
        
        return min(score, 100.0)
    
    def _calculate_clarity_score(self, content: str) -> float:
        """Calculate clarity score based on sentence structure."""
        if not content.strip():
            return 0.0
        
        sentences = re.split(r'[.!?]+', content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.0
        
        # Check for overly complex sentences
        complex_sentences = 0
        for sentence in sentences:
            words = sentence.split()
            if len(words) > 30:  # Very long sentences
                complex_sentences += 1
        
        complexity_ratio = complex_sentences / len(sentences)
        clarity_score = 100.0 - (complexity_ratio * 50)
        
        return max(clarity_score, 0.0)
    
    def _calculate_tone_score(self, content: str, target_audience: Optional[str]) -> float:
        """Calculate tone appropriateness score."""
        if not content.strip():
            return 0.0
        
        # Basic tone analysis (simplified)
        content_lower = content.lower()
        
        # Positive indicators
        positive_words = ['great', 'excellent', 'amazing', 'wonderful', 'fantastic']
        positive_count = sum(1 for word in positive_words if word in content_lower)
        
        # Professional indicators
        professional_words = ['therefore', 'however', 'furthermore', 'consequently']
        professional_count = sum(1 for word in professional_words if word in content_lower)
        
        # Casual indicators
        casual_words = ['awesome', 'cool', 'hey', 'wow', 'super']
        casual_count = sum(1 for word in casual_words if word in content_lower)
        
        # Score based on target audience
        base_score = 70.0
        
        if target_audience:
            if 'professional' in target_audience.lower() and professional_count > 0:
                base_score += 15
            elif 'casual' in target_audience.lower() and casual_count > 0:
                base_score += 15
        
        if positive_count > 0:
            base_score += 10
        
        return min(base_score, 100.0)
    
    def _generate_recommendations(
        self,
        content: str,
        score_breakdown: Dict[str, float],
        content_type: ContentType,
        target_audience: Optional[str]
    ) -> List[str]:
        """Generate improvement recommendations based on scores."""
        recommendations = []
        
        if score_breakdown.get("readability", 0) < 70:
            recommendations.append("Consider shortening sentences for better readability")
        
        if score_breakdown.get("seo", 0) < 60:
            recommendations.append("Include more relevant keywords naturally in your content")
        
        if score_breakdown.get("engagement", 0) < 70:
            recommendations.append("Add questions or direct address to increase reader engagement")
        
        if score_breakdown.get("clarity", 0) < 70:
            recommendations.append("Break down complex sentences for better clarity")
        
        if score_breakdown.get("tone", 0) < 70:
            recommendations.append("Adjust tone to better match your target audience")
        
        # Content type specific recommendations
        if content_type == ContentType.BLOG_POST:
            word_count = len(content.split())
            if word_count < 300:
                recommendations.append("Consider expanding content for better SEO (aim for 300+ words)")
        
        if not recommendations:
            recommendations.append("Great work! Your content scores well across all metrics.")
        
        return recommendations
    
    def _get_readability_grade(self, readability_score: float) -> str:
        """Convert readability score to grade level."""
        if readability_score >= 90:
            return "5th grade"
        elif readability_score >= 80:
            return "6th grade"
        elif readability_score >= 70:
            return "7th grade"
        elif readability_score >= 60:
            return "8th-9th grade"
        elif readability_score >= 50:
            return "10th-12th grade"
        else:
            return "College level"




