import asyncio
from app.services.vertex_ai_service import VertexAIService
from app.services.local_llm_service import LocalLLMService

async def main():
    v = VertexAIService()
    res = await v.generate_embeddings(["hello world"])  # via VertexAIService (local LLM in DEV)
    print("VertexAIService embeddings type:", type(res), "len:", len(res) if isinstance(res, list) else None)
    if isinstance(res, list) and res:
        print("first item type:", type(res[0]), "len:", (len(res[0]) if isinstance(res[0], list) else None))
        print("first item first5:", (res[0][:5] if isinstance(res[0], list) else res[0]))

    llm = LocalLLMService()
    raw = await llm.generate_embeddings(["hello world"])  # direct Ollama/OpenAI-compatible
    print("LocalLLMService embeddings type:", type(raw), "len:", len(raw) if isinstance(raw, list) else None)
    if isinstance(raw, list) and raw:
        print("first item type:", type(raw[0]), "len:", (len(raw[0]) if isinstance(raw[0], list) else None))
        print("first item first5:", (raw[0][:5] if isinstance(raw[0], list) else raw[0]))

if __name__ == "__main__":
    asyncio.run(main())
