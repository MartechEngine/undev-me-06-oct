"""
AI Enrichment Worker

Handles AI-powered enrichment for scans including:
- AI citation discovery
- Bot activity analysis
- ACS recommendation generation
"""
from typing import Dict, Any, Optional
from datetime import datetime, timezone

from app.worker.celery import celery
from app.db.session import SessionLocal
from app.core.logging import get_logger
from app.services.orchestration_bridge import OrchestrationBridge
from app.crud import scan_orchestration as scan_crud
from app.services.adapters.ai_citations_adapter import AICitationsAdapter
from app.services.vertex_ai_service import VertexAIService
from app.core.config import settings

logger = get_logger(__name__)


@celery.task(name="ai_enrichment.enrich_scan", soft_time_limit=600, time_limit=900)
def enrich_scan(
    *,
    scan_id: str,
    project_id: int,
    target_url: str,
    scan_type: str = "standard"
) -> Dict[str, Any]:
    """
    Enrich scan with AI-powered analysis.
    
    Args:
        scan_id: Unique scan identifier
        project_id: Project ID
        target_url: Target URL being scanned
        scan_type: Type of scan (quick, standard, deep)
        
    Returns:
        Dictionary with enrichment results
    """
    db = SessionLocal()
    try:
        # Notify orchestration that AI enrichment started
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_start(
                db=db,
                scan_id=scan_id,
                worker_type="ai_enrichment",
                worker_id=enrich_scan.request.id if hasattr(enrich_scan, 'request') else None
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of AI enrichment start: {e}")
        
        # Check if AI enrichment is enabled
        if not getattr(settings, "USE_VERTEX_AI_ENRICHMENT", False):
            logger.info("AI enrichment disabled via USE_VERTEX_AI_ENRICHMENT flag")
            result = {
                "scan_id": scan_id,
                "status": "skipped",
                "reason": "AI enrichment disabled",
                "citations": [],
                "recommendations": []
            }
            
            # Notify orchestration of completion (skipped)
            try:
                import asyncio
                asyncio.run(OrchestrationBridge.on_worker_complete(
                    db=db,
                    scan_id=scan_id,
                    worker_type="ai_enrichment",
                    results=result,
                    credits_consumed=0,
                    api_calls_made=0
                ))
            except Exception as e:
                logger.warning(f"Failed to notify orchestration of AI enrichment completion: {e}")
            
            return result
        
        # Initialize results
        citations = []
        bot_activity = {}
        recommendations = []
        credits_consumed = 0
        api_calls_made = 0
        
        # Step 1: AI Citation Discovery
        try:
            logger.info(f"Discovering AI citations for {target_url}")
            ai_citations_adapter = AICitationsAdapter()
            
            # Extract brand/domain from target URL
            from urllib.parse import urlparse
            parsed = urlparse(target_url)
            brand = parsed.netloc.replace('www.', '')
            
            citation_data = ai_citations_adapter.discover_citations(
                query=brand,
                project_id=project_id
            )
            
            if citation_data and isinstance(citation_data, dict):
                citations = citation_data.get("citations", [])
                api_calls_made += 1
                credits_consumed += 10  # Estimated cost
                
                logger.info(f"Found {len(citations)} AI citations for {brand}")
        except Exception as e:
            logger.error(f"AI citation discovery failed: {str(e)}", exc_info=True)
            citations = []
        
        # Step 2: Bot Activity Analysis (if deep scan)
        if scan_type == "deep":
            try:
                logger.info(f"Analyzing bot activity for {target_url}")
                
                # Placeholder for bot log analysis
                # TODO: Integrate with actual bot log adapter when available
                bot_activity = {
                    "analyzed": False,
                    "reason": "Bot log adapter not yet implemented",
                    "crawl_frequency": None,
                    "bot_types": []
                }
                
            except Exception as e:
                logger.error(f"Bot activity analysis failed: {str(e)}", exc_info=True)
                bot_activity = {"analyzed": False, "error": str(e)}
        
        # Step 3: Generate ACS Recommendations via Vertex AI
        try:
            logger.info(f"Generating ACS recommendations for {target_url}")
            
            # Load scan metrics for context
            orchestration = scan_crud.get_orchestration_by_scan_id(db, scan_id)
            metrics = {}
            if orchestration:
                from app.crud import scan_result as scan_result_crud
                scan_result = scan_result_crud.get_by_scan(
                    db=db,
                    project_id=project_id,
                    scan_id=scan_id,
                    page_id=None
                )
                if scan_result and hasattr(scan_result, 'metrics_json'):
                    metrics = scan_result.metrics_json or {}
            
            # Build AI prompt
            schema_coverage = metrics.get("schema_coverage", 0)
            avg_performance = metrics.get("avg_performance_score", 0)
            
            prompt = f"""You are an AI SEO expert specializing in AI Citation Score (ACS) optimization.

Target: {target_url}
Scan Type: {scan_type}
Schema Coverage: {schema_coverage}%
Avg Performance: {avg_performance}
Citations Found: {len(citations)}

Based on this data, provide 5-10 prioritized recommendations to improve AI citation visibility.
Focus on:
1. Schema markup improvements
2. Content structure for AI readability
3. E-E-A-T signals
4. Author markup and credentials
5. FAQ/Q&A content opportunities

Output as JSON array with fields: {{title, rationale, pillar, difficulty, impact, estimated_credits}}
"""
            
            # Use local LLM in dev mode, Vertex AI in production
            if getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False):
                # Use local rag-api via Docker (synchronous call in Celery worker)
                import requests
                try:
                    rag_api_url = getattr(settings, "RAG_API_URL", "http://rag-api:8000")
                    response = requests.post(
                        f"{rag_api_url}/v1/generate",
                        json={
                            "prompt": prompt,
                            "max_tokens": 1000,
                            "temperature": 0.7
                        },
                        timeout=30.0
                    )
                    response.raise_for_status()
                    response_text = response.json().get("text", "[]")
                except Exception as e:
                    logger.warning(f"Local LLM failed, using fallback: {e}")
                    response_text = "[]"
            else:
                # Use Vertex AI in production (sync wrapper)
                import asyncio
                ai_service = VertexAIService()
                response_text = asyncio.run(ai_service.generate_text(
                    prompt=prompt,
                    max_tokens=1000
                ))
            
            # Parse AI response
            import json
            try:
                recommendations = json.loads(response_text)
                if not isinstance(recommendations, list):
                    recommendations = []
            except:
                # Fallback: create basic recommendations
                recommendations = [
                    {
                        "title": "Improve Schema Markup Coverage",
                        "rationale": f"Current schema coverage is {schema_coverage}%. Aim for 80%+",
                        "pillar": "schema",
                        "difficulty": "medium",
                        "impact": "high",
                        "estimated_credits": 50
                    }
                ]
            
            api_calls_made += 1
            credits_consumed += 15  # Estimated AI cost
            
            logger.info(f"Generated {len(recommendations)} ACS recommendations")
            
        except Exception as e:
            logger.error(f"ACS recommendation generation failed: {str(e)}", exc_info=True)
            recommendations = []
        
        # Build final result
        result = {
            "scan_id": scan_id,
            "status": "completed",
            "citations": citations,
            "bot_activity": bot_activity,
            "recommendations": recommendations,
            "credits_consumed": credits_consumed,
            "api_calls_made": api_calls_made,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Notify orchestration of completion
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_complete(
                db=db,
                scan_id=scan_id,
                worker_type="ai_enrichment",
                results=result,
                credits_consumed=credits_consumed,
                api_calls_made=api_calls_made,
                artifacts=[
                    {
                        "type": "ai_citations",
                        "name": "AI Citations Discovery",
                        "key": f"ai-citations-{scan_id}",
                        "metadata": {"count": len(citations)}
                    },
                    {
                        "type": "acs_recommendations",
                        "name": "ACS Recommendations",
                        "key": f"acs-recs-{scan_id}",
                        "metadata": {"count": len(recommendations)}
                    }
                ]
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of AI enrichment completion: {e}")
        
        return result
        
    except Exception as e:
        logger.error(f"AI enrichment failed: {str(e)}", exc_info=True)
        
        # Notify orchestration of failure
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_fail(
                db=db,
                scan_id=scan_id,
                worker_type="ai_enrichment",
                error=e,
                error_details={"message": str(e)},
                retryable=True
            ))
        except Exception:
            pass
        
        raise
    finally:
        db.close()
