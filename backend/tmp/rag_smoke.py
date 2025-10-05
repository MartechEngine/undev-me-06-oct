import asyncio, time, traceback
from sqlalchemy.orm import Session
from app.core.dependencies import get_db
from app.models.user import User
from app.models.project import Project
from app.services.project_memory_service import ProjectMemoryService
from app.services.vertex_ai_service import VertexAIService

def safe_close(db):
    try:
        db.close()
    except Exception:
        pass

async def main():
    # Quick embedding smoke (should be 768 for nomic-embed-text)
    v = VertexAIService()
    emb = await v.generate_embeddings(["hello world"])
    print("Smoke EMB dims:", len(emb[0]) if emb and emb[0] else None)

    db: Session = next(get_db())
    try:
        email = "dev_local_llm@example.com"
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(email=email, hashed_password="x", is_active=True, is_verified=True)
            db.add(user); db.commit(); db.refresh(user)

        project = db.query(Project).filter(Project.owner_id == user.id, Project.name == "LLM Dev Project").first()
        if not project:
            project = Project(name="LLM Dev Project", owner_id=user.id, primary_domain="example.com")
            db.add(project); db.commit(); db.refresh(project)

        # Ingest sample content with unique source_id to avoid duplicates
        pms = ProjectMemoryService()
        source_id = f"demo-article-{int(time.time())}"
        content = (
            "Improving ecommerce site performance boosts SEO and conversions. "
            "Focus on Core Web Vitals, image optimization, caching, and minimizing JS. "
            "Use a CDN, compress assets, and lazy-load below-the-fold content."
        )
        res = await pms.ingest_content(
            project_id=project.id,
            source_id=source_id,
            source_type="library",
            content=content,
            title="Ecommerce Performance Guide"
        )
        print("Ingest:", res)

        # Semantic search
        results = await pms.semantic_search(
            project_id=project.id,
            query="how to speed up ecommerce site and improve core web vitals",
            limit=3,
            similarity_threshold=0.0,
            rerank=False
        )
        print("Search count:", len(results))
        for r in results:
            print("Top:", round(r.get("similarity_score", 0), 4), "-", r.get("title"), "|", r.get("source_type"))
    except Exception as e:
        print("ERROR:", e)
        traceback.print_exc()
    finally:
        safe_close(db)

if __name__ == "__main__":
    asyncio.run(main())
