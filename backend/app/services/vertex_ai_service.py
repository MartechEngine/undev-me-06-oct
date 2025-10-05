"""
Vertex AI Service for Google Cloud AI integration.

Provides text generation, embeddings, and other AI capabilities
for the Content Factory and Project Memory features.
"""
from typing import Optional, Dict, Any, List
from app.core.logging import get_logger
from app.core.config import settings
from app.services.local_llm_service import LocalLLMService

logger = get_logger(__name__)


class VertexAIService:
    """
    Service for interacting with Google Cloud Vertex AI.
    Provides text generation, embeddings, and other AI capabilities.
    """

    def __init__(self):
        self.model_name = "text-bison"  # Default model for text generation
        self.embedding_model = "textembedding-gecko"  # Default for embeddings
        self.local_llm: Optional[LocalLLMService] = None
        # Prefer local LLM in DEV when enabled
        try:
            if settings.DEV_MODE and getattr(settings, "USE_LOCAL_LLM", False):
                self.local_llm = LocalLLMService()
                logger.info("VertexAIService using LocalLLMService for development")
        except Exception as e:
            logger.warning("LocalLLMService init failed; falling back to mocks", error=str(e))

    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        top_p: float = 0.95,
        top_k: int = 40,
        **kwargs
    ) -> str:
        """
        Generate text using Vertex AI.

        In production, this would make actual API calls to Google Cloud Vertex AI.
        For development, routes to a local LLM when enabled; otherwise returns mock responses.
        """
        # Prefer local LLM when configured
        if self.local_llm is not None:
            return await self.local_llm.generate_text(
                prompt=prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=top_p,
                top_k=top_k,
                **kwargs,
            )
        if settings.DEV_MODE and settings.USE_MOCK_APIS:
            logger.info("Mock Vertex AI text generation", prompt_len=len(prompt), temperature=temperature)
            return self._mock_generate_text(prompt, max_tokens)
        else:
            # Production implementation would go here
            logger.error("Production Vertex AI not implemented yet")
            return "Production Vertex AI implementation required"

    async def generate_embeddings(
        self,
        texts: List[str],
        model: Optional[str] = None,
        **kwargs
    ) -> List[List[float]]:
        """
        Generate embeddings for text using Vertex AI.

        In production, this would make actual API calls.
        For development, routes to a local LLM when enabled; otherwise returns mock embeddings.
        """
        if self.local_llm is not None:
            res = await self.local_llm.generate_embeddings(texts=texts, model=model)
            # Normalize to 2D list shape: List[List[float]]
            try:
                if res and isinstance(res[0], float):
                    res = [res]
            except Exception:
                pass
            return res
        if settings.DEV_MODE and settings.USE_MOCK_APIS:
            logger.info("Mock Vertex AI embeddings", text_count=len(texts))
            return self._mock_generate_embeddings(texts)
        else:
            # Production implementation would go here
            logger.error("Production Vertex AI embeddings not implemented yet")
            return [[0.0] * 768 for _ in texts]  # Mock 768-dim embeddings

    async def analyze_text(
        self,
        text: str,
        analysis_type: str = "sentiment",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze text using Vertex AI.

        In production, this would make actual API calls.
        For development, returns mock analysis.
        """
        if settings.DEV_MODE and settings.USE_MOCK_APIS:
            logger.info("Mock Vertex AI text analysis", analysis_type=analysis_type)
            return self._mock_analyze_text(text, analysis_type)
        else:
            # Production implementation would go here
            logger.error("Production Vertex AI analysis not implemented yet")
            return {"error": "Not implemented"}

    def _mock_generate_text(self, prompt: str, max_tokens: int) -> str:
        """Generate mock text response for development."""
        # Simple mock based on prompt keywords
        if "research" in prompt.lower():
            return "Based on comprehensive market research, we found that..."
        elif "blog" in prompt.lower():
            return "Welcome to our latest blog post where we explore..."
        elif "copy" in prompt.lower():
            return "Discover the perfect solution for your business needs..."
        else:
            return "Thank you for your query. Here's a comprehensive response covering the key points you mentioned."

    def _mock_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate mock embeddings for development."""
        # Return mock 768-dimensional embeddings
        import random
        import hashlib
        embeddings: List[List[float]] = []
        for t in texts:
            # Stable per-text seed using sha256 instead of hash()
            seed_int = int(hashlib.sha256(t.encode("utf-8")).hexdigest()[:8], 16)
            rng = random.Random(seed_int)
            embedding = [rng.uniform(-1.0, 1.0) for _ in range(768)]
            embeddings.append(embedding)
        return embeddings

    def _mock_analyze_text(self, text: str, analysis_type: str) -> Dict[str, Any]:
        """Generate mock text analysis for development."""
        if analysis_type == "sentiment":
            return {
                "sentiment": "positive",
                "confidence": 0.85,
                "scores": {"positive": 0.85, "neutral": 0.10, "negative": 0.05}
            }
        elif analysis_type == "entities":
            return {
                "entities": ["technology", "innovation", "business"],
                "confidence": 0.75
            }
        else:
            return {"analysis_type": analysis_type, "result": "Mock analysis completed"}
