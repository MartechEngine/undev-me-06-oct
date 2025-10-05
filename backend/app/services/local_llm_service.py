"""
Local LLM Service (Ollama)

Provides async helpers to call a local LLM server for:
- Text generation
- Embeddings generation

Default target is Ollama on the Windows host, reachable from Docker via
http://host.docker.internal:11434
"""
from __future__ import annotations

from typing import List, Optional, Dict, Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalLLMService:
    """Lightweight async client for a local LLM server (Ollama by default)."""

    def __init__(self):
        # Check if we should use rag-api (preferred in dev)
        use_rag_api = getattr(settings, "USE_RAG_API", False)
        
        if use_rag_api:
            # Use rag-api service
            self.provider = "rag-api"
            self.base_url = getattr(settings, "RAG_API_BASE_URL", "http://rag-api:8100")
            self.text_model = "default"  # rag-api handles model selection
            self.embeddings_model = "default"
        else:
            # Fallback to Ollama
            self.provider = (getattr(settings, "LOCAL_LLM_PROVIDER", None) or "ollama")
            self.base_url = (getattr(settings, "LOCAL_LLM_BASE_URL", None) or "http://host.docker.internal:11434")
            self.text_model = (getattr(settings, "LOCAL_LLM_TEXT_MODEL", None) or "llama3.1:8b-instruct-q4_K_M")
            self.embeddings_model = (getattr(settings, "LOCAL_LLM_EMBEDDINGS_MODEL", None) or "nomic-embed-text")
        
        self.api_key = getattr(settings, "LOCAL_LLM_API_KEY", None)
        # Keep client for reuse
        # Longer, granular timeouts for potentially slow generations
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(connect=10.0, read=180.0, write=60.0, pool=None),
        )
        logger.info(
            "LocalLLMService initialized",
            provider=self.provider,
            base_url=self.base_url,
            text_model=self.text_model,
            embeddings_model=self.embeddings_model,
            use_rag_api=use_rag_api,
        )

    async def close(self):
        try:
            await self._client.aclose()
        except Exception:
            pass

    async def generate_text(
        self,
        prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        top_p: float = 0.95,
        top_k: int = 40,
        **kwargs: Any,
    ) -> str:
        """Generate text using rag-api or Ollama.
        Maps Vertex-style params to the appropriate format.
        """
        target_model = model or self.text_model
        try:
            if self.provider == "rag-api":
                # Use rag-api's /generate endpoint
                payload = {
                    "prompt": prompt,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                resp = await self._client.post("/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data.get("response", "") or data.get("text", "")
            elif self.provider in ("openai", "openai_compatible"):
                headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
                payload = {
                    "model": target_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": temperature,
                    "top_p": top_p,
                    "max_tokens": max_tokens,
                }
                resp = await self._client.post("/v1/chat/completions", json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices") or []
                if choices:
                    msg = choices[0].get("message") or {}
                    return msg.get("content", "") or ""
                return ""
            else:
                # Default to Ollama
                # Try streamed NDJSON first for better resilience on large outputs
                payload: Dict[str, Any] = {
                    "model": target_model,
                    "prompt": prompt,
                    "stream": True,
                    "options": {
                        "temperature": temperature,
                        "top_p": top_p,
                        "top_k": top_k,
                        # Ollama uses num_predict for max tokens to generate
                        "num_predict": max_tokens,
                    },
                }

                # Attempt streaming assembly
                try:
                    import json
                    text_parts: list[str] = []
                    async with self._client.stream("POST", "/api/generate", json=payload) as sresp:
                        sresp.raise_for_status()
                        async for line in sresp.aiter_lines():
                            if not line:
                                continue
                            try:
                                obj = json.loads(line)
                                chunk = obj.get("response", "")
                            except Exception:
                                # Fallback: treat raw line as text
                                chunk = line
                            if chunk:
                                text_parts.append(chunk)
                    assembled = ("".join(text_parts)).strip()
                    if assembled:
                        return assembled
                except Exception as stream_err:
                    logger.warning("Ollama stream assembly failed; falling back to non-stream", error=str(stream_err))

                # Fallback to non-stream request
                payload["stream"] = False
                resp = await self._client.post("/api/generate", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return (data.get("response", "") or "").strip()
        except Exception as e:
            logger.warning(
                "Local LLM text generation failed, returning empty string",
                error=str(e),
                provider=self.provider,
                base_url=self.base_url,
                model=target_model,
            )
            return ""

    async def generate_embeddings(
        self,
        texts: List[str],
        model: Optional[str] = None,
        **kwargs: Any,
    ) -> List[List[float]]:
        """Generate embeddings using rag-api or Ollama.
        """
        target_model = model or self.embeddings_model
        results: List[List[float]] = []
        try:
            if self.provider == "rag-api":
                # Use rag-api's /embed endpoint
                payload = {"texts": texts}
                resp = await self._client.post("/embed", json=payload)
                resp.raise_for_status()
                data = resp.json()
                embeddings = data.get("embeddings", [])
                return embeddings if embeddings else [[0.0] * 768 for _ in texts]
            elif self.provider in ("openai", "openai_compatible"):
                headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
                payload = {"model": target_model, "input": texts}
                resp = await self._client.post("/v1/embeddings", json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json() or {}
                items = data.get("data") or []
                for item in items:
                    emb = item.get("embedding")
                    if isinstance(emb, list):
                        results.append(emb)
                # If some inputs were not returned, pad with zeros
                while len(results) < len(texts):
                    results.append([0.0] * getattr(settings, "EMBEDDING_VECTOR_DIM", 1536))
                return results
            else:
                for t in texts:
                    payload = {"model": target_model, "input": t}
                    resp = await self._client.post("/api/embeddings", json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    emb = data.get("embedding")
                    if isinstance(emb, list) and len(emb) > 0:
                        results.append(emb)
                    else:
                        # Handle alternative shapes some servers may return
                        alts = data.get("embeddings")
                        added = False
                        if isinstance(alts, list) and len(alts) > 0:
                            first = alts[0]
                            if isinstance(first, list) and len(first) > 0:
                                results.append(first)
                                added = True
                            elif isinstance(first, dict):
                                e = first.get("embedding")
                                if isinstance(e, list) and len(e) > 0:
                                    results.append(e)
                                    added = True
                        if not added:
                            results.append([0.0] * 768)
                return results
        except Exception as e:
            logger.warning("Local LLM embeddings failed, using zero vector fallback", error=str(e))
            if not results:
                results = [[0.0] * getattr(settings, "EMBEDDING_VECTOR_DIM", 1536) for _ in texts]
            return results
