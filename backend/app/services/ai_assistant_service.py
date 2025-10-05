"""
AI Assistant Service

Core service for handling AI Assistant conversations with Project Memory integration.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from pydantic import BaseModel
import time
import uuid

from app.core.config import settings
from app.core.logging import get_logger
from app.crud import project_memory as memory_crud

logger = get_logger(__name__)


class AIResponse(BaseModel):
    """Response from AI Assistant service."""
    content: str
    model_used: str
    tokens_used: int
    processing_time_ms: int
    project_memory_used: Optional[Dict[str, Any]] = None
    citations: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[str] = None


class AIAssistantService:
    """Service for AI Assistant functionality with Project Memory grounding."""
    
    def __init__(self, db: Session):
        self.db = db
        self.model_name = "gpt-4"  # Default model
        
    async def generate_response(
        self,
        conversation_id: uuid.UUID,
        user_message: str,
        project_id: Optional[int] = None,
        context_type: str = "general"
    ) -> AIResponse:
        """
        Generate an AI response grounded in Project Memory.
        """
        start_time = time.time()
        
        try:
            # Retrieve relevant project memory if project context is available
            project_memory_context = None
            citations = []
            
            if project_id:
                project_memory_context = await self._get_relevant_memory(
                    project_id=project_id,
                    query=user_message,
                    context_type=context_type
                )
                
                if project_memory_context:
                    citations = self._build_citations(project_memory_context)
            
            # Generate AI response (mock implementation for now)
            response_content = await self._generate_ai_response(
                user_message=user_message,
                project_memory=project_memory_context,
                context_type=context_type
            )
            
            # Calculate processing time
            processing_time = int((time.time() - start_time) * 1000)
            
            # Determine confidence score based on available context
            confidence_score = self._calculate_confidence_score(
                project_memory_context, context_type
            )
            
            return AIResponse(
                content=response_content,
                model_used=self.model_name,
                tokens_used=self._estimate_tokens(user_message + response_content),
                processing_time_ms=processing_time,
                project_memory_used=project_memory_context,
                citations=citations,
                confidence_score=confidence_score
            )
            
        except Exception as e:
            logger.error(f"Failed to generate AI response: {str(e)}")
            # Return fallback response
            return AIResponse(
                content="I apologize, but I'm having trouble processing your request right now. Please try again.",
                model_used=self.model_name,
                tokens_used=50,
                processing_time_ms=int((time.time() - start_time) * 1000),
                confidence_score="low"
            )
    
    async def _get_relevant_memory(
        self,
        project_id: int,
        query: str,
        context_type: str,
        limit: int = 5
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve relevant project memory chunks for the query.
        """
        try:
            # Use semantic search on project memory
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
                        "id": str(chunk.id),
                        "content": chunk.content,
                        "source_type": chunk.source_type,
                        "source_id": chunk.source_id,
                        "similarity_score": getattr(chunk, 'similarity_score', 0.0)
                    }
                    for chunk in memory_chunks
                ],
                "total_chunks": len(memory_chunks),
                "query": query
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve project memory: {str(e)}")
            return None
    
    def _build_citations(self, project_memory: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Build citation objects from project memory chunks.
        """
        citations = []
        
        for chunk in project_memory.get("chunks", []):
            citations.append({
                "id": chunk["id"],
                "source_type": chunk["source_type"],
                "source_id": chunk["source_id"],
                "similarity_score": chunk.get("similarity_score", 0.0),
                "snippet": chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"]
            })
        
        return citations
    
    async def _generate_ai_response(
        self,
        user_message: str,
        project_memory: Optional[Dict[str, Any]] = None,
        context_type: str = "general"
    ) -> str:
        """
        Generate AI response using external AI service (mock implementation).
        """
        # Mock AI response generation
        if settings.DEV_MODE:
            return self._generate_mock_response(user_message, project_memory, context_type)
        
        # In production, this would call actual AI service (OpenAI, etc.)
        # For now, return a contextual mock response
        return self._generate_mock_response(user_message, project_memory, context_type)
    
    def _generate_mock_response(
        self,
        user_message: str,
        project_memory: Optional[Dict[str, Any]] = None,
        context_type: str = "general"
    ) -> str:
        """
        Generate a mock AI response for development.
        """
        base_response = f"I understand you're asking about: '{user_message}'"
        
        if project_memory and project_memory.get("chunks"):
            chunk_count = len(project_memory["chunks"])
            base_response += f"\n\nBased on {chunk_count} relevant pieces of information from your project data, "
            
            if context_type == "scan_analysis":
                base_response += "I can help you analyze your scan results and provide insights on SEO improvements."
            elif context_type == "content_creation":
                base_response += "I can assist with content strategy and creation based on your project's existing content."
            else:
                base_response += "I can provide contextual assistance based on your project information."
        else:
            base_response += "\n\nI'd be happy to help! For more specific insights, try asking about a particular project or scan result."
        
        return base_response
    
    def _calculate_confidence_score(
        self,
        project_memory: Optional[Dict[str, Any]],
        context_type: str
    ) -> str:
        """
        Calculate confidence score based on available context.
        """
        if not project_memory:
            return "low"
        
        chunk_count = len(project_memory.get("chunks", []))
        avg_similarity = sum(
            chunk.get("similarity_score", 0.0) 
            for chunk in project_memory.get("chunks", [])
        ) / max(chunk_count, 1)
        
        if chunk_count >= 3 and avg_similarity > 0.7:
            return "high"
        elif chunk_count >= 1 and avg_similarity > 0.5:
            return "medium"
        else:
            return "low"
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Rough estimation of token count.
        """
        # Rough approximation: 1 token ≈ 4 characters
        return len(text) // 4




