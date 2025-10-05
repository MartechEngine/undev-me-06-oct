from typing import List, Any, Dict
import httpx
from .config import settings

# LangChain community imports (optional)
try:
    from langchain_community.embeddings import OllamaEmbeddings
except Exception:  # pragma: no cover - optional dependency at runtime
    OllamaEmbeddings = None


class EmbeddingsProvider:
    def __init__(self) -> None:
        self.provider = settings.EMBEDDINGS_PROVIDER
        self.model = settings.EMBEDDINGS_MODEL
        # Provider-specific bases
        self.ollama_base = getattr(settings, "OLLAMA_BASE_URL", None)
        self.openai_base = getattr(settings, "OPENAI_BASE_URL", None)
        self.openai_key = getattr(settings, "OPENAI_API_KEY", None)
        self.tei_base = getattr(settings, "TEI_BASE_URL", None)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        if self.provider == "ollama":
            return self._embed_ollama(texts)
        if self.provider == "tei":
            return self._embed_tei(texts)
        if self.provider == "openai":
            return self._embed_openai(texts)
        if self.provider == "vertex":
            # Placeholder for future implementation
            raise NotImplementedError("Vertex embeddings not implemented yet in rag-api")
        raise NotImplementedError(f"Embeddings provider '{self.provider}' is not implemented")

    def _embed_ollama(self, texts: List[str]) -> List[List[float]]:
        if OllamaEmbeddings is None:
            raise RuntimeError("OllamaEmbeddings not available. Ensure langchain-community is installed.")
        emb = OllamaEmbeddings(model=self.model, base_url=self.ollama_base)
        return emb.embed_documents(texts)

    def _embed_tei(self, texts: List[str]) -> List[List[float]]:
        if not self.tei_base:
            raise RuntimeError("TEI_BASE_URL not configured for TEI provider")
        # HuggingFace TEI typically exposes POST /embed with {"inputs": ["..."]}
        url = f"{self.tei_base.rstrip('/')}/embed"
        payload: Dict[str, Any] = {"inputs": texts}
        # TEI returns a list-of-lists or an object with key 'embeddings'
        with httpx.Client(timeout=60) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            if isinstance(data.get("embeddings"), list):
                return data["embeddings"]
        raise RuntimeError("Unexpected TEI response shape for embeddings")

    def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        base = (self.openai_base or "https://api.openai.com/v1").rstrip("/")
        url = f"{base}/embeddings"
        headers = {}
        if self.openai_key:
            headers["Authorization"] = f"Bearer {self.openai_key}"
        payload: Dict[str, Any] = {"model": self.model, "input": texts}
        with httpx.Client(timeout=60) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json() or {}
        items = data.get("data") or []
        vectors: List[List[float]] = []
        for it in items:
            emb = it.get("embedding")
            if isinstance(emb, list):
                vectors.append(emb)
        # If API returned a single vector for a single string input
        if not vectors and isinstance(data.get("embedding"), list):
            vectors = [data["embedding"]]
        if len(vectors) != len(texts):
            # Pad to expected count to avoid caller errors
            while len(vectors) < len(texts):
                vectors.append([0.0] * settings.VECTOR_DIM)
        return vectors
