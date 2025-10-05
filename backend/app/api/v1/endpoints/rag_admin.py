from fastapi import APIRouter, Request
import httpx
from app.core.config import settings

router = APIRouter()

DEFAULT_RAG_BASE = "http://rag-api:8100"


@router.get("/dev/rag/status", tags=["dev", "rag"])
async def rag_status(request: Request):
    # Collect backend flags
    flags = {
        "USE_RAG_API": getattr(settings, "USE_RAG_API", False),
        "RAG_API_BASE_URL": getattr(settings, "RAG_API_BASE_URL", None) or DEFAULT_RAG_BASE,
        "USE_LOCAL_LLM": getattr(settings, "USE_LOCAL_LLM", False),
        "LOCAL_LLM_PROVIDER": getattr(settings, "LOCAL_LLM_PROVIDER", None),
        "LOCAL_LLM_BASE_URL": getattr(settings, "LOCAL_LLM_BASE_URL", None),
        "LOCAL_LLM_TEXT_MODEL": getattr(settings, "LOCAL_LLM_TEXT_MODEL", None),
        "LOCAL_LLM_EMBEDDINGS_MODEL": getattr(settings, "LOCAL_LLM_EMBEDDINGS_MODEL", None),
    }

    # Propagate/attach request id if present
    req_id = request.headers.get("X-Request-ID")
    headers = {"X-Request-ID": req_id} if req_id else {}

    rag_base = flags["RAG_API_BASE_URL"]
    rag_status_data = None
    rag_ok = False

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{rag_base}/status", headers=headers)
            resp.raise_for_status()
            rag_status_data = resp.json()
            rag_ok = True
    except Exception as e:
        rag_status_data = {"error": str(e)}

    return {
        "request_id": req_id,
        "backend_flags": flags,
        "rag_api": {
            "ok": rag_ok,
            "base_url": rag_base,
            "status": rag_status_data,
        },
    }
