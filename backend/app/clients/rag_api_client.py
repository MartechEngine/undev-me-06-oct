from typing import Any, Dict, List, Optional
import httpx
from app.core.config import settings


DEFAULT_BASE_URL = "http://rag-api:8100"


class RagApiClient:
    def __init__(self, base_url: Optional[str] = None, timeout: float = 30.0) -> None:
        self.base_url = base_url or settings.RAG_API_BASE_URL or DEFAULT_BASE_URL
        self.timeout = timeout

    async def ingest(
        self,
        *,
        project_id: int,
        source_id: str,
        source_type: str,
        title: Optional[str],
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload = {
            "project_id": project_id,
            "source_id": source_id,
            "source_type": source_type,
            "title": title,
            "content": content,
            "metadata": metadata or {},
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/ingest", json=payload)
            resp.raise_for_status()
            return resp.json()

    async def query(
        self,
        *,
        project_id: int,
        query: str,
        top_k: int = 10,
        threshold: float = 0.0,
        rerank: bool = False,
    ) -> Dict[str, Any]:
        payload = {
            "project_id": project_id,
            "query": query,
            "top_k": top_k,
            "threshold": threshold,
            "rerank": rerank,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/query", json=payload)
            resp.raise_for_status()
            return resp.json()


client = RagApiClient()
