import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import (
    projects, scans, dcs_results, scan_history,
    dashboard_sse, global_screenshots, creative_studio,
    project_memory, ai_agent, rank_tracker, keyword_research, link_building,
    screenshot_viewer, gsc, activities, content_planner,
    social_ads, content_repurpose, market_research, content_audit,
    invitations, reporting, health, ai_assistant, asset_library,
    ai_writer_studio, security_audit, market_explorer, notifications,
    ai_cost_optimization, competitive_features, auth, credits, sse,
    credit_packs, payments, users, imports, artifacts, budgets, budget_dashboard, catalogs,
    gateway, ai_competitors, library, data_banks, dev_status, auth_2fa, local_seo, rag_admin,
    visual_health, crawled_pages,
)
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.initial_data import ensure_default_credit_packs
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.sse_manager import sse_manager
from app.core.sse_bridge import start_scan_events_bridge, stop_scan_events_bridge
from app.services.credit_maintenance import (
    start_reservation_extension_worker,
    stop_reservation_extension_worker,
)
from app.core.orchestrator import scan_orchestrator
from app.core.job_processor import job_processor, JobRequest, JobScope
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from app.core.errors import AppError, map_value_error, error_response
from sqlalchemy.exc import ProgrammingError
from pathlib import Path
import json
try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None  # type: ignore


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup logging
    setup_logging(log_level=settings.LOG_LEVEL)
    
    # Start SSE manager and orchestrator
    await sse_manager.start()
    # Start legacy->unified SSE bridge
    await start_scan_events_bridge()
    # Start background worker to extend near-expiry credit reservations (feature-flagged)
    if settings.CREDIT_RESERVATION_EXTENSION_ENABLED:
        await start_reservation_extension_worker()
    
    # Register deprecated orchestrator examples only in DEV_MODE to avoid confusion in prod
    if settings.DEV_MODE:
        async def example_crawl_handler(execution, subtask):
            """Example crawl subtask handler."""
            # Simulate crawl work
            await asyncio.sleep(2)
            subtask.actual_credits = subtask.estimated_credits
            return {"pages_crawled": 10, "issues_found": 5}
        
        async def example_analysis_handler(execution, subtask):
            """Example analysis subtask handler."""
            # Simulate analysis work
            await asyncio.sleep(3)
            subtask.actual_credits = subtask.estimated_credits
            return {"analysis_score": 85, "recommendations": 3}
        
        scan_orchestrator.register_subtask_handler("crawl", example_crawl_handler)
        scan_orchestrator.register_subtask_handler("analysis", example_analysis_handler)
        
        # Register example external API job handlers
        async def example_serp_handler(request: JobRequest):
            """Example SERP API job handler."""
            await asyncio.sleep(1)  # Simulate API call
            return {
                "results": [
                    {"title": "Example Result", "url": "https://example.com", "rank": 1}
                ],
                "total_results": 1000
            }
        
        async def example_ai_handler(request: JobRequest):
            """Example AI API job handler."""
            await asyncio.sleep(2)  # Simulate AI processing
            return {
                "analysis": "This is an AI-generated analysis",
                "confidence": 0.85,
                "recommendations": ["Improve content quality", "Add more keywords"]
            }
        
        job_processor.register_job_handler("serp_api", example_serp_handler)
        job_processor.register_job_handler("ai_analysis", example_ai_handler)

    # In dev mode, optionally auto-create schema and seed defaults.
    # In prod, use Alembic migrations and managed seed scripts.
    if settings.DEV_MODE and settings.DEV_AUTO_CREATE_SCHEMA:
        Base.metadata.create_all(bind=engine, checkfirst=True)
        db = SessionLocal()
        try:
            ensure_default_credit_packs(db)
        finally:
            db.close()
    # Export OpenAPI docs in DEV mode (best-effort)
    if settings.DEV_MODE:
        try:
            # __file__ is typically /app/app/main.py inside the container.
            # parents: ["/app/app", "/app", "/"]. We want project root: "/app".
            base = Path(__file__).resolve().parents[1]  # project root (/app)
            docs_dir = base / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            spec = app.openapi()
            json_path = docs_dir / "openapi.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(spec, f, ensure_ascii=False, indent=2)
            if yaml is not None:
                yaml_path = docs_dir / "openapi.yaml"
                with open(yaml_path, "w", encoding="utf-8") as f:
                    yaml.safe_dump(spec, f, sort_keys=False)
        except Exception as e:  # pragma: no cover
            # Non-fatal in dev
            pass
    yield
    # Shutdown SSE manager
    await stop_scan_events_bridge()
    # Stop reservation extension worker if running
    if settings.CREDIT_RESERVATION_EXTENSION_ENABLED:
        await stop_reservation_extension_worker()
    await sse_manager.stop()


app = FastAPI(title="Martech Engine", lifespan=lifespan)

# CORS for local frontend (Next.js dev server and legacy Vite)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(auth_2fa.router, prefix="/api/v1/auth/2fa", tags=["auth_2fa"])
app.include_router(credits.router, prefix="/api/v1/credits", tags=["credits"])
app.include_router(sse.router, prefix="/api/v1/sse", tags=["sse"])
app.include_router(projects.router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(scans.router, prefix="/api/v1/scans", tags=["scans"])
# Canonical DCS-ACS aliases (non-breaking): expose /api/v1/dcs-acs/* while keeping legacy paths
app.include_router(scans.alias_router, prefix="/api/v1", tags=["dcs-acs"]) 
app.include_router(dcs_results.alias_router, prefix="/api/v1", tags=["dcs-acs"]) 
app.include_router(crawled_pages.alias_router, prefix="/api/v1", tags=["dcs-acs"]) 
app.include_router(credit_packs.router, prefix="/api/v1/credit-packs", tags=["credit_packs"])
app.include_router(payments.router, prefix="/api/v1/payments", tags=["payments"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(invitations.router, prefix="/api/v1/invitations", tags=["invitations"])
app.include_router(reporting.router, prefix="/api/v1/reporting", tags=["reporting"])
app.include_router(imports.router, prefix="/api/v1", tags=["imports"])
app.include_router(artifacts.router, prefix="/api/v1", tags=["artifacts"])
app.include_router(budgets.router, prefix="/api/v1/budgets", tags=["budgets"])
app.include_router(budget_dashboard.router, tags=["budgets"])  # router has its own prefix
app.include_router(gateway.router, prefix="/api/v1/gateway", tags=["gateway"])
app.include_router(ai_competitors.router, prefix="/api/v1/ai-competitors", tags=["ai_competitors"])
app.include_router(library.router, prefix="/api/v1/library", tags=["library"])
app.include_router(scan_history.router, prefix="/api/v1", tags=["scan-history"])
app.include_router(dashboard_sse.router, prefix="/api/v1", tags=["dashboard-sse"])
app.include_router(notifications.router, prefix="/api/v1/notifications", tags=["notifications"])
app.include_router(ai_cost_optimization.router, prefix="/api/v1/ai-cost", tags=["ai_cost_optimization"])
app.include_router(competitive_features.router, prefix="/api/v1/projects/{project_id}/competitive", tags=["competitive_features"])
app.include_router(dcs_results.router, prefix="/api/v1", tags=["dcs_results"])
app.include_router(crawled_pages.router, prefix="/api/v1", tags=["crawled_pages"])
app.include_router(global_screenshots.router, prefix="/api/v1", tags=["global_screenshots"])
app.include_router(creative_studio.router, prefix="/api/v1", tags=["creative_studio"])
app.include_router(project_memory.router, prefix="/api/v1", tags=["project_memory"])
app.include_router(ai_agent.router, prefix="/api/v1", tags=["ai_agent"])
app.include_router(catalogs.router, tags=["catalogs"])  # exposes /api/v1/catalogs/*
app.include_router(rank_tracker.router, prefix="/api/v1/rank-tracker", tags=["rank_tracker"])
app.include_router(keyword_research.router, prefix="/api/v1/projects/{project_id}/keyword-research", tags=["keyword_research"])
app.include_router(link_building.router, prefix="/api/v1/projects/{project_id}/link-building", tags=["link_building"])
app.include_router(screenshot_viewer.router, prefix="/api/v1/screenshots", tags=["screenshot_viewer"])
app.include_router(gsc.router, prefix="/api/v1", tags=["gsc"])
app.include_router(activities.router, prefix="/api/v1", tags=["activities"])
app.include_router(content_planner.router, prefix="/api/v1/content-planner", tags=["content-planner"])
app.include_router(social_ads.router, prefix="/api/v1/social-ads", tags=["social-ads"])
app.include_router(content_repurpose.router, prefix="/api/v1/content-repurpose", tags=["content-repurpose"])
app.include_router(market_research.router, prefix="/api/v1/market-research", tags=["market-research"])
app.include_router(content_audit.router, prefix="/api/v1/content-audit", tags=["content-audit"])
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(ai_assistant.router, prefix="/api/v1", tags=["ai-assistant"])
app.include_router(asset_library.router, prefix="/api/v1", tags=["asset-library"])
app.include_router(ai_writer_studio.router, prefix="/api/v1", tags=["ai-writer-studio"])
app.include_router(data_banks.router, prefix="/api/v1/data-banks", tags=["data-banks"])
app.include_router(security_audit.router, prefix="/api/v1/security", tags=["security-audit"])
app.include_router(market_explorer.router, prefix="/api/v1/market-explorer", tags=["market-explorer"])
app.include_router(dev_status.router, prefix="/api/v1/dev", tags=["dev-status"])
app.include_router(rag_admin.router, prefix="/api/v1", tags=["dev", "rag"])
app.include_router(visual_health.router, prefix="/api/v1/visual-health", tags=["visual-health"]) 

# Canonical SEO Toolkit aliases (non-breaking): expose /api/v1/seo-toolkit/* while keeping legacy paths
app.include_router(rank_tracker.router, prefix="/api/v1/seo-toolkit/rank-tracker", tags=["seo-toolkit", "rank_tracker"]) 
## Removed non-project mounts for KR/LB/Competitive to satisfy Path(project_id) dependency
app.include_router(rank_tracker.alias_router, prefix="/api/v1", tags=["seo-toolkit", "rank_tracker"]) 

# Project-scoped SEO Toolkit aliases
app.include_router(keyword_research.router, prefix="/api/v1/projects/{project_id}/seo-toolkit/keyword-research", tags=["seo-toolkit", "keyword_research"]) 
app.include_router(link_building.router, prefix="/api/v1/projects/{project_id}/seo-toolkit/link-building", tags=["seo-toolkit", "link_building"]) 
app.include_router(competitive_features.router, prefix="/api/v1/projects/{project_id}/seo-toolkit/competitive-features", tags=["seo-toolkit", "competitive_features"]) 
app.include_router(local_seo.router, prefix="/api/v1/projects/{project_id}/seo-toolkit/local-seo", tags=["seo-toolkit", "local-seo"]) 

# Legacy-style project-scoped mounts for Local SEO
app.include_router(local_seo.router, prefix="/api/v1/projects/{project_id}/local-seo", tags=["local-seo"]) 

@app.get("/", tags=["Default"])
async def root():
    return {"message": "Welcome to the Martech Engine"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)


# Unified error handling
@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError):
    return error_response(exc)


@app.exception_handler(ValueError)
async def handle_value_error(request: Request, exc: ValueError):
    mapped = map_value_error(exc)
    if mapped is not None:
        return error_response(mapped)
    # Default invalid input
    return JSONResponse(
        status_code=400,
        content={"error": {"code": "INVALID_INPUT", "message": str(exc) or "Invalid input"}},
    )

# Optional embedded test server for pytest runs
from app.core.test_server import start_embedded_test_server
start_embedded_test_server(app)




