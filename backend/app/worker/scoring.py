"""
Scoring Worker

Calculates final DCS and ACS scores after aggregation and AI enrichment.
"""
from typing import Dict, Any
from datetime import datetime, timezone

from app.worker.celery import celery
from app.db.session import SessionLocal
from app.core.logging import get_logger
from app.services.orchestration_bridge import OrchestrationBridge
from app.crud import scan_result as scan_result_crud
from app.crud import scan_orchestration as scan_crud
from app.services.score_aggregation import compute_dcs, aggregate_pillar_scores

logger = get_logger(__name__)


@celery.task(name="scoring.calculate_final_scores", soft_time_limit=180, time_limit=300)
def calculate_final_scores(
    *,
    scan_id: str,
    project_id: int
) -> Dict[str, Any]:
    """
    Calculate final DCS and ACS scores.
    
    Args:
        scan_id: Unique scan identifier
        project_id: Project ID
        
    Returns:
        Dictionary with final scores
    """
    db = SessionLocal()
    try:
        # Notify orchestration that scoring started
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_start(
                db=db,
                scan_id=scan_id,
                worker_type="scoring",
                worker_id=calculate_final_scores.request.id if hasattr(calculate_final_scores, 'request') else None
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of scoring start: {e}")
        
        # Get scan result
        scan_result = scan_result_crud.get_by_scan(
            db=db,
            project_id=project_id,
            scan_id=scan_id,
            page_id=None
        )
        
        if not scan_result:
            raise ValueError(f"Scan result not found for scan_id: {scan_id}")
        
        # Get analyzer results from scan_result.scores_json
        analyzer_results = scan_result.scores_json or {}
        if not analyzer_results:
            logger.warning(f"No analyzer results found for scan {scan_id}")
            analyzer_results = {}
        
        # Calculate DCS score
        dcs_result = compute_dcs(analyzer_results)
        pillar_scores = aggregate_pillar_scores(dcs_result)
        
        dcs_score = dcs_result.get("dcs", 0)
        
        # Calculate ACS score from metrics
        metrics = scan_result.metrics_json or {}
        
        # ACS calculation based on multiple factors
        schema_coverage = metrics.get("schema_coverage", 0)
        llm_readiness = metrics.get("llm_readiness", {})
        avg_answerability = llm_readiness.get("summary", {}).get("avg_answerability", 0.5) if isinstance(llm_readiness, dict) else 0.5
        avg_evidence = llm_readiness.get("summary", {}).get("avg_evidence", 0.5) if isinstance(llm_readiness, dict) else 0.5
        avg_author_visibility = llm_readiness.get("summary", {}).get("avg_author_visibility", 0.5) if isinstance(llm_readiness, dict) else 0.5
        
        # ACS formula: weighted average of factors (scale 0-5)
        acs_score = (
            (schema_coverage * 0.3) +  # 30% weight on schema
            (avg_answerability * 5 * 0.25) +  # 25% weight on answerability
            (avg_evidence * 5 * 0.25) +  # 25% weight on evidence
            (avg_author_visibility * 5 * 0.2)  # 20% weight on author signals
        )
        
        # Clamp to 0-5 range
        acs_score = max(0, min(5, acs_score))
        
        # Update scan result with final scores
        updated_metrics = metrics.copy()
        updated_metrics.update({
            "final_dcs_score": dcs_score,
            "final_acs_score": acs_score,
            "pillar_scores": pillar_scores,
            "scoring_timestamp": datetime.now(timezone.utc).isoformat(),
            "scoring_version": "1.0"
        })
        
        scan_result_crud.update_scan_result(
            db=db,
            scan_id=scan_id,
            project_id=project_id,
            scores_json=analyzer_results,
            metrics_json=updated_metrics,
            status="completed"
        )
        
        result = {
            "scan_id": scan_id,
            "status": "completed",
            "dcs_score": dcs_score,
            "acs_score": acs_score,
            "pillar_scores": pillar_scores,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        logger.info(
            f"Scoring complete for scan {scan_id}",
            extra={
                "scan_id": scan_id,
                "dcs_score": dcs_score,
                "acs_score": acs_score
            }
        )
        
        # Notify orchestration of completion
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_complete(
                db=db,
                scan_id=scan_id,
                worker_type="scoring",
                results=result,
                credits_consumed=0,  # Scoring is computational, no external API costs
                api_calls_made=0
            ))
        except Exception as e:
            logger.warning(f"Failed to notify orchestration of scoring completion: {e}")
        
        return result
        
    except Exception as e:
        logger.error(f"Scoring failed: {str(e)}", exc_info=True)
        
        # Notify orchestration of failure
        try:
            import asyncio
            asyncio.run(OrchestrationBridge.on_worker_fail(
                db=db,
                scan_id=scan_id,
                worker_type="scoring",
                error=e,
                error_details={"message": str(e)},
                retryable=True
            ))
        except Exception:
            pass
        
        raise
    finally:
        db.close()
