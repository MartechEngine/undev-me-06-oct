"""
Scan Orchestration Service

credit management, and comprehensive progress monitoring.
"""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import uuid
import asyncio
import json
from urllib.parse import urlparse

from app.core.config import settings
from app.core.logging import get_logger
from app.models.scan_orchestration import (
    ScanOrchestration, ScanSubtask, ScanStageLog, ScanArtifact,
    ScanStage, SubtaskType, SubtaskStatus
)
from app.crud import scan_orchestration as scan_crud
from app.crud import scan_result as scan_result_crud
from app.services.credit_service import CreditService
from app.core.sse_manager import sse_manager, SSEEventType
from app.services.vertex_ai_service import VertexAIService
# Lazy import worker tasks inside methods to avoid circular imports
# from app.worker.aggregation import aggregate_scan_results  # imported lazily in _aggregate_results
from app.models.user import User
from app.services.gateway_service import call_provider_internal

logger = get_logger(__name__)


class ScanOrchestrationService:
    """Service for managing scan orchestration workflow."""
    
    def __init__(self, db: Session):
        self.db = db
        self.credit_service = CreditService(db)
        # Use the global SSE manager instance to ensure all publishers hit the same pipeline
        self.sse_manager = sse_manager
        
    async def create_scan_orchestration(
        self,
        project_id: int,
        user_id: int,
        scan_type: str,
        target_url: str,
        scan_config: Optional[Dict[str, Any]] = None,
        priority: int = 5
    ) -> ScanOrchestration:
        """
        Create a new scan orchestration with subtask planning.
        """
        try:
            # Idempotency: if an orchestration with the same (project_id, scan_type, target_url)
            # exists and is not in a terminal stage, reuse it instead of creating a new one.
            existing = (
                self.db.query(ScanOrchestration)
                .filter(
                    ScanOrchestration.project_id == project_id,
                    ScanOrchestration.scan_type == scan_type,
                    ScanOrchestration.target_url == target_url,
                    ScanOrchestration.current_stage.notin_([
                        ScanStage.COMPLETED,
                        ScanStage.FAILED,
                        ScanStage.CANCELED,
                    ]),
                )
                .order_by(ScanOrchestration.queued_at.desc())
                .first()
            )
            if existing:
                logger.info(
                    "Reusing existing orchestration %s for project %s scan_type=%s target=%s",
                    existing.id,
                    project_id,
                    scan_type,
                    target_url,
                )
                return existing

            scan_id = str(uuid.uuid4())
            
            # Plan subtasks based on scan type and configuration
            subtasks_plan = self._plan_subtasks(scan_type, scan_config or {})
            
            # Estimate credits and duration
            estimated_credits = self._estimate_credits(subtasks_plan)
            estimated_duration = self._estimate_duration(subtasks_plan)
            
            # Create orchestration
            orchestration = scan_crud.create_orchestration(
                db=self.db,
                project_id=project_id,
                user_id=user_id,
                scan_id=scan_id,
                scan_type=scan_type,
                target_url=target_url,
                scan_config=scan_config,
                priority=priority,
                estimated_credits=estimated_credits,
                estimated_duration_minutes=estimated_duration,
                total_subtasks=len(subtasks_plan)
            )
            
            # Create subtasks
            for subtask_plan in subtasks_plan:
                scan_crud.create_subtask(
                    db=self.db,
                    orchestration_id=orchestration.id,
                    subtask_type=subtask_plan["type"],
                    subtask_name=subtask_plan["name"],
                    subtask_key=subtask_plan["key"],
                    subtask_config=subtask_plan.get("config", {}),
                    depends_on=subtask_plan.get("depends_on", []),
                    execution_order=subtask_plan.get("order", 0),
                    can_run_parallel=subtask_plan.get("parallel", True),
                    timeout_minutes=subtask_plan.get("timeout", 30),
                    max_retries=subtask_plan.get("max_retries", 2)
                )
            
            # Log initial stage
            scan_crud.create_stage_log(
                db=self.db,
                orchestration_id=orchestration.id,
                to_stage=ScanStage.QUEUED,
                event_type="orchestration_created",
                message=f"Scan orchestration created with {len(subtasks_plan)} subtasks"
            )
            
            # Emit SSE event
            await self._emit_scan_event(
                project_id=project_id,
                scan_id=scan_id,
                event_type=SSEEventType.SCAN_STARTED,
                data={
                    "orchestration_id": str(orchestration.id),
                    "scan_type": scan_type,
                    "target_url": target_url,
                    "estimated_credits": estimated_credits,
                    "estimated_duration_minutes": estimated_duration,
                    "total_subtasks": len(subtasks_plan)
                }
            )
            
            logger.info(f"Created scan orchestration: {orchestration.id}")
            return orchestration
            
        except Exception as e:
            logger.error(f"Failed to create scan orchestration: {str(e)}")
            raise
    
    async def transition_stage(
        self,
        orchestration_id: uuid.UUID,
        new_stage: ScanStage,
        reason: Optional[str] = None,
        event_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Transition scan orchestration to a new stage.
        """
        try:
            orchestration = scan_crud.get_orchestration(self.db, orchestration_id)
            if not orchestration:
                raise ValueError("Orchestration not found")
            
            old_stage = orchestration.current_stage
            
            # Validate transition
            if not self._is_valid_transition(old_stage, new_stage):
                logger.warning(f"Invalid stage transition: {old_stage} -> {new_stage}")
                return False
            
            # Update orchestration stage
            scan_crud.update_orchestration_stage(
                db=self.db,
                orchestration_id=orchestration_id,
                new_stage=new_stage,
                previous_stage=old_stage
            )
            
            # Log stage transition
            scan_crud.create_stage_log(
                db=self.db,
                orchestration_id=orchestration_id,
                from_stage=old_stage,
                to_stage=new_stage,
                event_type="stage_transition",
                transition_reason=reason,
                event_data=event_data,
                message=f"Stage transition: {old_stage} -> {new_stage}"
            )
            
            # Handle stage-specific logic
            await self._handle_stage_entry(orchestration, new_stage)
            
            # Emit SSE event
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.STAGE_CHANGED,
                data={
                    "orchestration_id": str(orchestration_id),
                    "from_stage": old_stage,
                    "to_stage": new_stage,
                    "reason": reason,
                    "progress_percentage": orchestration.progress_percentage
                }
            )
            
            logger.info(f"Stage transition: {orchestration_id} {old_stage} -> {new_stage}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to transition stage: {str(e)}")
            return False
    
    async def start_subtask(
        self,
        subtask_id: uuid.UUID,
        worker_id: str,
        worker_node: Optional[str] = None
    ) -> bool:
        """
        Start execution of a subtask.
        """
        try:
            subtask = scan_crud.get_subtask(self.db, subtask_id)
            if not subtask:
                raise ValueError("Subtask not found")
            
            # Check dependencies
            if not await self._check_subtask_dependencies(subtask):
                logger.info(f"Subtask dependencies not satisfied: {subtask_id}")
                return False
            
            # Update subtask status
            scan_crud.update_subtask_status(
                db=self.db,
                subtask_id=subtask_id,
                status=SubtaskStatus.RUNNING,
                worker_id=worker_id,
                worker_node=worker_node,
                started_at=datetime.utcnow()
            )
            
            # Log subtask start
            scan_crud.create_stage_log(
                db=self.db,
                orchestration_id=subtask.orchestration_id,
                to_stage=subtask.orchestration.current_stage,
                event_type="subtask_started",
                subtask_id=subtask_id,
                worker_id=worker_id,
                message=f"Subtask started: {subtask.subtask_name}"
            )
            
            # Update orchestration progress
            await self._update_orchestration_progress(subtask.orchestration_id)
            
            logger.info(f"Started subtask: {subtask_id} on worker {worker_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start subtask: {str(e)}")
            return False
    
    async def complete_subtask(
        self,
        subtask_id: uuid.UUID,
        results: Dict[str, Any],
        artifacts: Optional[List[Dict[str, Any]]] = None,
        credits_consumed: int = 0,
        api_calls_made: int = 0
    ) -> bool:
        """
        Complete a subtask with results and artifacts.
        """
        try:
            subtask = scan_crud.get_subtask(self.db, subtask_id)
            if not subtask:
                raise ValueError("Subtask not found")
            
            # Update subtask completion
            scan_crud.complete_subtask(
                db=self.db,
                subtask_id=subtask_id,
                results=results,
                artifacts_generated=artifacts or [],
                credits_consumed=credits_consumed,
                api_calls_made=api_calls_made,
                completed_at=datetime.utcnow()
            )
            
            # Create artifact records
            if artifacts:
                for artifact in artifacts:
                    scan_crud.create_artifact(
                        db=self.db,
                        orchestration_id=subtask.orchestration_id,
                        subtask_id=subtask_id,
                        artifact_type=artifact.get("type", "unknown"),
                        artifact_name=artifact.get("name", ""),
                        artifact_key=artifact.get("key", str(uuid.uuid4())),
                        file_path=artifact.get("file_path"),
                        file_size_bytes=artifact.get("file_size"),
                        mime_type=artifact.get("mime_type"),
                        storage_uri=artifact.get("storage_uri"),
                        artifact_metadata=artifact.get("metadata", {})
                    )
            
            # Log subtask completion
            scan_crud.create_stage_log(
                db=self.db,
                orchestration_id=subtask.orchestration_id,
                to_stage=subtask.orchestration.current_stage,
                event_type="subtask_completed",
                subtask_id=subtask_id,
                message=f"Subtask completed: {subtask.subtask_name}"
            )
            
            # Update orchestration progress
            await self._update_orchestration_progress(subtask.orchestration_id)
            
            # Check if orchestration stage should advance
            await self._check_stage_advancement(subtask.orchestration_id)
            
            logger.info(f"Completed subtask: {subtask_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to complete subtask: {str(e)}")
            return False
    
    async def fail_subtask(
        self,
        subtask_id: uuid.UUID,
        error_details: Dict[str, Any],
        retry: bool = True
    ) -> bool:
        """
        Mark a subtask as failed and optionally retry.
        """
        try:
            subtask = scan_crud.get_subtask(self.db, subtask_id)
            if not subtask:
                raise ValueError("Subtask not found")
            
            # Check if retry is possible and desired
            should_retry = (
                retry and 
                subtask.retry_count < subtask.max_retries and
                error_details.get("retryable", True)
            )
            
            if should_retry:
                # Increment retry count and reset to pending
                scan_crud.retry_subtask(
                    db=self.db,
                    subtask_id=subtask_id,
                    error_details=error_details
                )
                
                # Log retry
                scan_crud.create_stage_log(
                    db=self.db,
                    orchestration_id=subtask.orchestration_id,
                    to_stage=subtask.orchestration.current_stage,
                    event_type="subtask_retry",
                    subtask_id=subtask_id,
                    message=f"Subtask retry {subtask.retry_count + 1}: {subtask.subtask_name}"
                )
                
                logger.info(f"Retrying subtask: {subtask_id}")
            else:
                # Mark as permanently failed
                scan_crud.fail_subtask(
                    db=self.db,
                    subtask_id=subtask_id,
                    error_details=error_details
                )
                
                # Log failure
                scan_crud.create_stage_log(
                    db=self.db,
                    orchestration_id=subtask.orchestration_id,
                    to_stage=subtask.orchestration.current_stage,
                    event_type="subtask_failed",
                    subtask_id=subtask_id,
                    event_data=error_details,
                    message=f"Subtask failed: {subtask.subtask_name}"
                )
                
                # Update orchestration progress
                await self._update_orchestration_progress(subtask.orchestration_id)
                
                # Check if orchestration should fail
                await self._check_orchestration_failure(subtask.orchestration_id)
                
                logger.error(f"Failed subtask: {subtask_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle subtask failure: {str(e)}")
            return False
    
    def _plan_subtasks(self, scan_type: str, scan_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Plan subtasks based on scan type and configuration."""
        subtasks = []
        
        # Normalize scan_type input (handle legacy formats)
        scan_type_normalized = scan_type.lower().strip()
        if scan_type_normalized in ["complete_scan", "comprehensive", "full"]:
            scan_type_normalized = "deep"
        elif scan_type_normalized == "quick_scan":
            scan_type_normalized = "quick"
        
        if scan_type_normalized == "deep":
            subtasks.extend([
                {
                    "type": SubtaskType.CRAWL_DISCOVERY,
                    "name": "Website Discovery",
                    "key": "crawl_discovery",
                    "order": 1,
                    "parallel": False,
                    "timeout": 45,
                    "config": {"max_pages": scan_config.get("max_pages", 100)}
                },
                {
                    "type": SubtaskType.TECHNICAL_SEO,
                    "name": "Technical SEO Analysis",
                    "key": "technical_seo",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 30
                },
                {
                    "type": SubtaskType.CONTENT_ANALYSIS,
                    "name": "Content Analysis",
                    "key": "content_analysis",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 30
                },
                {
                    "type": SubtaskType.PERFORMANCE_CHECK,
                    "name": "Performance Analysis",
                    "key": "performance_check",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 25
                },
                {
                    "type": SubtaskType.ACCESSIBILITY_AUDIT,
                    "name": "Accessibility Audit",
                    "key": "accessibility_audit",
                    "order": 3,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 20
                },
                {
                    "type": SubtaskType.SECURITY_SCAN,
                    "name": "Security Scan",
                    "key": "security_scan",
                    "order": 3,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 35
                },
                {
                    "type": SubtaskType.AI_CITATION_DISCOVERY,
                    "name": "AI Citation Discovery",
                    "key": "ai_citation_discovery",
                    "order": 4,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 15,
                },
                {
                    "type": SubtaskType.AI_READINESS_AUDIT,
                    "name": "AI Readiness Audit",
                    "key": "ai_readiness_audit",
                    "order": 4,
                    "parallel": True,
                    "depends_on": ["technical_seo", "content_analysis", "performance_check"],
                    "timeout": 15,
                },
                {
                    "type": SubtaskType.FAQ_SNIPPET_RECOMMENDATIONS,
                    "name": "FAQ & Snippet Recommendations",
                    "key": "faq_snippets",
                    "order": 5,
                    "parallel": True,
                    "depends_on": ["ai_readiness_audit"],
                    "timeout": 10,
                },
            ])
        elif scan_type_normalized == "quick":
            subtasks.extend([
                {
                    "type": SubtaskType.PAGE_ANALYSIS,
                    "name": "Page Analysis",
                    "key": "page_analysis",
                    "order": 1,
                    "parallel": False,
                    "timeout": 15
                },
                {
                    "type": SubtaskType.TECHNICAL_SEO,
                    "name": "Basic SEO Check",
                    "key": "basic_seo",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["page_analysis"],
                    "timeout": 10
                }
            ])
        elif scan_type_normalized == "standard":
            subtasks.extend([
                {
                    "type": SubtaskType.PAGE_ANALYSIS,
                    "name": "Page Analysis",
                    "key": "page_analysis",
                    "order": 1,
                    "parallel": False,
                    "timeout": 15
                },
                {
                    "type": SubtaskType.TECHNICAL_SEO,
                    "name": "Basic SEO Check",
                    "key": "basic_seo",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["page_analysis"],
                    "timeout": 10
                }
            ])
            # Standard scan: balanced coverage
            subtasks.extend([
                {
                    "type": SubtaskType.CRAWL_DISCOVERY,
                    "name": "Website Discovery",
                    "key": "crawl_discovery",
                    "order": 1,
                    "parallel": False,
                    "timeout": 30,
                    "config": {"max_pages": scan_config.get("max_pages", 50)}
                },
                {
                    "type": SubtaskType.TECHNICAL_SEO,
                    "name": "Technical SEO Analysis",
                    "key": "technical_seo",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 20
                },
                {
                    "type": SubtaskType.CONTENT_ANALYSIS,
                    "name": "Content Analysis",
                    "key": "content_analysis",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 20
                },
                {
                    "type": SubtaskType.PERFORMANCE_CHECK,
                    "name": "Performance Analysis",
                    "key": "performance_check",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["crawl_discovery"],
                    "timeout": 15
                }
            ])
        elif scan_type_normalized == "competitor":
            subtasks.extend([
                {
                    "type": SubtaskType.COMPETITOR_ANALYSIS,
                    "name": "Competitor Analysis",
                    "key": "competitor_analysis",
                    "order": 1,
                    "parallel": False,
                    "timeout": 30
                },
                {
                    "type": SubtaskType.KEYWORD_RESEARCH,
                    "name": "Keyword Research",
                    "key": "keyword_research",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["competitor_analysis"],
                    "timeout": 25
                },
                {
                    "type": SubtaskType.BACKLINK_ANALYSIS,
                    "name": "Backlink Analysis",
                    "key": "backlink_analysis",
                    "order": 2,
                    "parallel": True,
                    "depends_on": ["competitor_analysis"],
                    "timeout": 20
                }
            ])
        
        return subtasks
    
    def _estimate_credits(self, subtasks_plan: List[Dict[str, Any]]) -> int:
        """Estimate credit consumption for subtasks."""
        credit_estimates = {
            SubtaskType.CRAWL_DISCOVERY: 50,
            SubtaskType.PAGE_ANALYSIS: 10,
            SubtaskType.TECHNICAL_SEO: 25,
            SubtaskType.CONTENT_ANALYSIS: 30,
            SubtaskType.PERFORMANCE_CHECK: 20,
            SubtaskType.ACCESSIBILITY_AUDIT: 15,
            SubtaskType.SECURITY_SCAN: 35,
            SubtaskType.COMPETITOR_ANALYSIS: 40,
            SubtaskType.KEYWORD_RESEARCH: 30,
            SubtaskType.BACKLINK_ANALYSIS: 25,
            SubtaskType.AI_CITATION_DISCOVERY: 18,
            SubtaskType.AI_READINESS_AUDIT: 22,
            SubtaskType.FAQ_SNIPPET_RECOMMENDATIONS: 12,
        }
        
        total_credits = 0
        for subtask in subtasks_plan:
            subtask_type = subtask.get("type")
            base_credits = credit_estimates.get(subtask_type, 20)
            
            # Apply configuration multipliers
            config = subtask.get("config", {})
            if subtask_type == SubtaskType.CRAWL_DISCOVERY:
                max_pages = config.get("max_pages", 100)
                base_credits = int(base_credits * (max_pages / 100))
            
            total_credits += base_credits
        
        return total_credits
    
    def _estimate_duration(self, subtasks_plan: List[Dict[str, Any]]) -> int:
        """Estimate total duration in minutes."""
        # Calculate parallel execution groups
        max_duration = 0
        current_group_duration = 0
        
        for subtask in sorted(subtasks_plan, key=lambda x: x.get("order", 0)):
            timeout = subtask.get("timeout", 30)
            
            if subtask.get("parallel", True):
                current_group_duration = max(current_group_duration, timeout)
            else:
                max_duration += current_group_duration + timeout
                current_group_duration = 0
        
        max_duration += current_group_duration
        return max_duration

    def _load_scan_metrics(self, orchestration: ScanOrchestration) -> Dict[str, Any]:
        """Fetch metrics JSON for a scan orchestration, if available."""
        try:
            scan_result = scan_result_crud.get_by_scan(
                db=self.db,
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                page_id=None,
            )
            if scan_result and getattr(scan_result, "metrics_json", None):
                metrics = scan_result.metrics_json
                if isinstance(metrics, dict):
                    return metrics
        except Exception as exc:
            logger.warning(
                "Failed to load scan metrics for orchestration",
                exc_info=exc,
                orchestration_id=str(orchestration.id),
                scan_id=orchestration.scan_id,
            )
        return {}

    async def _execute_ai_readiness(self, orchestration: ScanOrchestration) -> Dict[str, Any]:
        """Resolve AI readiness payload from aggregated metrics with safe fallbacks."""
        metrics = self._load_scan_metrics(orchestration)
        readiness = metrics.get("llm_readiness") if isinstance(metrics, dict) else None
        eeat = metrics.get("e_e_a_t") if isinstance(metrics, dict) else None

        if isinstance(readiness, dict) and readiness.get("summary"):
            payload = {
                "used_ai": bool(readiness.get("used_ai")),
                "provider": readiness.get("provider"),
                "pages": readiness.get("pages", []),
                "summary": readiness.get("summary", {}),
                "e_e_a_t": eeat or {},
            }
            return payload

        heuristic_summary: Dict[str, Any] = {
            "avg_answerability": 0.5,
            "avg_evidence": 0.5,
            "avg_author_visibility": 0.5,
        }
        if isinstance(metrics, dict) and "schema_coverage" in metrics:
            heuristic_summary["schema_coverage"] = metrics["schema_coverage"]
        if isinstance(metrics, dict) and "avg_performance_score" in metrics:
            heuristic_summary["avg_performance_score"] = metrics["avg_performance_score"]

        return {
            "used_ai": False,
            "provider": None,
            "pages": [],
            "summary": heuristic_summary,
            "e_e_a_t": eeat or {},
        }

    async def _execute_faq_snippet_generation(self, orchestration: ScanOrchestration) -> Dict[str, Any]:
        """Resolve FAQ/snippet recommendations from metrics or build heuristics."""
        metrics = self._load_scan_metrics(orchestration)
        faq = metrics.get("faq_recommendations") if isinstance(metrics, dict) else None

        if isinstance(faq, dict) and faq.get("recommendations"):
            return {
                "used_ai": bool(faq.get("used_ai")),
                "provider": faq.get("provider"),
                "recommendations": faq.get("recommendations", []),
            }

        recommendations: List[Dict[str, Any]] = []
        clusters = (
            (metrics.get("content_clusters") or {}).get("top_clusters")
            if isinstance(metrics, dict)
            else []
        )
        if isinstance(clusters, list):
            for cluster in clusters:
                if not isinstance(cluster, dict):
                    continue
                for url in cluster.get("sample_urls", [])[:1]:
                    if not isinstance(url, str):
                        continue
                    title_hint = urlparse(url).path.replace("/", " ").strip() or "your page"
                    recommendations.append(
                        {
                            "url": url,
                            "questions": [
                                f"What is {title_hint}?",
                                f"Why is {title_hint} important?",
                                f"How can I get started with {title_hint}?",
                            ],
                            "snippet": f"Learn key details about {title_hint} and how it supports your audience.",
                        }
                    )
                if len(recommendations) >= 3:
                    break

        if not recommendations:
            target_url = orchestration.target_url or ""
            path_hint = urlparse(target_url).path.replace("/", " ").strip() or "your offering"
            recommendations.append(
                {
                    "url": target_url,
                    "questions": [
                        f"What is {path_hint}?",
                        f"Who benefits from {path_hint}?",
                        f"Where can I learn more about {path_hint}?",
                    ],
                    "snippet": f"Discover how {path_hint} helps visitors and where to explore further information.",
                }
            )

        return {
            "used_ai": False,
            "provider": None,
            "recommendations": recommendations,
        }
    
    def _is_valid_transition(self, from_stage: str, to_stage: str) -> bool:
        """Validate stage transition according to state machine rules."""
        # Normalize inputs to ScanStage enum if needed (DB stores strings)
        try:
            if not isinstance(from_stage, ScanStage):
                from_stage = ScanStage(str(from_stage))
        except Exception:
            return False
        try:
            if not isinstance(to_stage, ScanStage):
                to_stage = ScanStage(str(to_stage))
        except Exception:
            return False
        valid_transitions = {
            ScanStage.QUEUED: [ScanStage.RESERVING_CREDITS, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.RESERVING_CREDITS: [ScanStage.RUNNING_SUBTASKS, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.RUNNING_SUBTASKS: [ScanStage.AGGREGATING, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.AGGREGATING: [ScanStage.AI_ENRICHMENT, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.AI_ENRICHMENT: [ScanStage.SCORING, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.SCORING: [ScanStage.COMPLETED, ScanStage.FAILED, ScanStage.CANCELED],
            ScanStage.COMPLETED: [],
            ScanStage.FAILED: [],
            ScanStage.CANCELED: []
        }
        
        return to_stage in valid_transitions.get(from_stage, [])
    
    async def _handle_stage_entry(self, orchestration: ScanOrchestration, new_stage: ScanStage):
        """Handle stage-specific logic when entering a new stage."""
        if new_stage == ScanStage.RESERVING_CREDITS:
            await self._reserve_credits(orchestration)
        elif new_stage == ScanStage.RUNNING_SUBTASKS:
            await self._start_eligible_subtasks(orchestration)
        elif new_stage == ScanStage.AGGREGATING:
            await self._aggregate_results(orchestration)
        elif new_stage == ScanStage.AI_ENRICHMENT:
            await self._enrich_with_ai(orchestration)
        elif new_stage == ScanStage.SCORING:
            await self._calculate_scores(orchestration)
        elif new_stage == ScanStage.COMPLETED:
            await self._finalize_orchestration(orchestration)
    
    async def _reserve_credits(self, orchestration: ScanOrchestration):
        """Reserve credits for the scan orchestration."""
        try:
            # In DEV/TEST modes, perform a soft reservation and continue even if credits are insufficient
            if getattr(settings, "DEV_MODE", False) or getattr(settings, "TEST_SYNC_MODE", False):
                if orchestration.estimated_credits:
                    scan_crud.update_orchestration(
                        db=self.db,
                        orchestration_id=orchestration.id,
                        update_data={
                            "reserved_credits": orchestration.estimated_credits,
                            "reservation_key": "dev-soft-reserve",
                        },
                    )
                    await self._emit_scan_event(
                        project_id=orchestration.project_id,
                        scan_id=orchestration.scan_id,
                        event_type=SSEEventType.BUDGET_UPDATED,
                        data={
                            "reserved_credits": orchestration.estimated_credits,
                            "consumed_credits": orchestration.consumed_credits or 0,
                        },
                    )
            else:
                if orchestration.estimated_credits:
                    reservation = await self.credit_service.reserve_credits(
                        user_id=orchestration.user_id,
                        amount=orchestration.estimated_credits,
                        purpose=f"Scan: {orchestration.scan_type}",
                        ttl_seconds=7200,  # 2 hours reservation (extended)
                        project_id=orchestration.project_id,
                        meta={"scan_id": orchestration.scan_id},
                    )
                    scan_crud.update_orchestration(
                        db=self.db,
                        orchestration_id=orchestration.id,
                        update_data={
                            "reserved_credits": orchestration.estimated_credits,
                            "reservation_key": reservation,
                        },
                    )
                    # Emit budget update after reserve
                    await self._emit_scan_event(
                        project_id=orchestration.project_id,
                        scan_id=orchestration.scan_id,
                        event_type=SSEEventType.BUDGET_UPDATED,
                        data={
                            "reserved_credits": orchestration.estimated_credits,
                            "consumed_credits": orchestration.consumed_credits or 0,
                        },
                    )
            # Proceed to run subtasks after reserve (or immediately if no credits were estimated)
            await self.transition_stage(
                orchestration.id,
                ScanStage.RUNNING_SUBTASKS,
                reason="Credits reserved" if orchestration.estimated_credits else "No credits to reserve"
            )
        except Exception as e:
            # In DEV/TEST modes, do not fail orchestration on reservation errors
            if getattr(settings, "DEV_MODE", False) or getattr(settings, "TEST_SYNC_MODE", False):
                logger.warning("Credit reservation failed in DEV/TEST mode; continuing without hard failure", error=str(e))
                await self.transition_stage(
                    orchestration.id,
                    ScanStage.RUNNING_SUBTASKS,
                    reason="Credit reservation skipped in DEV/TEST",
                )
            else:
                logger.error(f"Failed to reserve credits: {str(e)}")
                await self.transition_stage(
                    orchestration.id,
                    ScanStage.FAILED,
                    reason="Credit reservation failed"
                )
    
    async def _start_eligible_subtasks(self, orchestration: ScanOrchestration):
        """Start subtasks that are eligible to run."""
        # This integrates with our Celery workers for crawl/pagespeed and stubs others for now.
        logger.info(f"Starting eligible subtasks for orchestration: {orchestration.id}")
        try:
            # Load user (for email)
            user = self.db.query(User).filter(User.id == orchestration.user_id).first()
            user_email = getattr(user, "email", None) or "user@example.com"

            pending = scan_crud.get_orchestration_subtasks(self.db, orchestration.id)
            for sub in pending:
                # Only consider pending subtasks whose dependencies are satisfied
                if sub.status != SubtaskStatus.PENDING:
                    continue
                if not await self._check_subtask_dependencies(sub):
                    continue

                # Mark as running
                await self.start_subtask(subtask_id=sub.id, worker_id="orchestrator")

                # Route by type
                try:
                    if sub.subtask_type == SubtaskType.CRAWL_DISCOVERY:
                        # Enqueue a crawl of the target URL (depth 1)
                        try:
                            from app.worker.crawl import fetch_crawl as _fetch_crawl  # lazy import
                        except Exception as _e:
                            raise RuntimeError(f"Failed to import crawl worker: {_e}")
                        _fetch_crawl.delay(
                            user_email=user_email,
                            project_id=orchestration.project_id,
                            envelope_id=f"scan:{orchestration.scan_id}:crawl",
                            url=orchestration.target_url,
                            depth=int((sub.subtask_config or {}).get("depth", 1)),
                            force_refresh=False,
                            purpose="crawl_discovery",
                            idempotency_key=f"{orchestration.scan_id}:crawl",
                            scan_id=orchestration.scan_id,
                            page_id=None,
                        )
                        # Stub-complete immediately to progress orchestration; actual crawl runs independently
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results={"enqueued": True, "task": "fetch_crawl", "target": orchestration.target_url},
                            artifacts=[],
                            credits_consumed=0,
                            api_calls_made=0,
                        )
                    elif sub.subtask_type == SubtaskType.PERFORMANCE_CHECK or sub.subtask_type == SubtaskType.PAGE_ANALYSIS:
                        # Enqueue a PSI fetch for the target URL (desktop)
                        try:
                            from app.worker.pagespeed import fetch_pagespeed as _fetch_pagespeed  # lazy import
                        except Exception as _e:
                            raise RuntimeError(f"Failed to import pagespeed worker: {_e}")
                        _fetch_pagespeed.delay(
                            user_email=user_email,
                            project_id=orchestration.project_id,
                            envelope_id=f"scan:{orchestration.scan_id}:psi",
                            url=orchestration.target_url,
                            strategy=(sub.subtask_config or {}).get("strategy", "desktop"),
                            force_refresh=False,
                            purpose="performance_check",
                            idempotency_key=f"{orchestration.scan_id}:psi",
                            scan_id=orchestration.scan_id,
                            page_id=None,
                        )
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results={"enqueued": True, "task": "fetch_pagespeed", "target": orchestration.target_url},
                            artifacts=[],
                            credits_consumed=0,
                            api_calls_made=0,
                        )
                    elif sub.subtask_type == SubtaskType.AI_CITATION_DISCOVERY:
                        # Use gateway to call ai_citations discover endpoint
                        try:
                            brand = orchestration.target_url
                            payload, _ttl, _src, _rkey = call_provider_internal(
                                self.db,
                                current_user=user,
                                provider="ai_citations",
                                endpoint="discover",
                                project_id=orchestration.project_id,
                                envelope_id=f"scan:{orchestration.scan_id}:ai",
                                params={"query": brand},
                                stale_ok=True,
                            )
                        except Exception as e:
                            payload = {"ok": False, "error": str(e)[:200]}
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results={"provider": "ai_citations", "endpoint": "discover", "payload": payload},
                            artifacts=[],
                            credits_consumed=0,
                            api_calls_made=1,
                        )
                        # Record a lightweight artifact record for tracing
                        try:
                            scan_crud.create_artifact(
                                db=self.db,
                                orchestration_id=orchestration.id,
                                subtask_id=sub.id,
                                artifact_type="ai_citations_discovery",
                                artifact_name="observed_citations",
                                artifact_key=f"ai-citations-{orchestration.scan_id}",
                                artifact_metadata={"query": brand, "ok": bool(payload.get("ok", True))},
                            )
                        except Exception:
                            pass
                    elif sub.subtask_type == SubtaskType.AI_READINESS_AUDIT:
                        readiness_payload = await self._execute_ai_readiness(orchestration)
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results=readiness_payload,
                            artifacts=[],
                            credits_consumed=0,
                            api_calls_made=1 if readiness_payload.get("used_ai") else 0,
                        )
                    elif sub.subtask_type == SubtaskType.FAQ_SNIPPET_RECOMMENDATIONS:
                        faq_payload = await self._execute_faq_snippet_generation(orchestration)
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results=faq_payload,
                            artifacts=[
                                {
                                    "type": "faq_snippet_recommendations",
                                    "name": "FAQ & Snippet Drafts",
                                    "key": f"faq-snippets-{orchestration.scan_id}",
                                    "metadata": {
                                        "count": len(faq_payload.get("recommendations", [])),
                                        "used_ai": faq_payload.get("used_ai"),
                                        "provider": faq_payload.get("provider"),
                                    },
                                }
                            ],
                            credits_consumed=0,
                            api_calls_made=1 if faq_payload.get("used_ai") else 0,
                        )
                    else:
                        # Stub-complete other subtasks for now; future implementations will produce real outputs
                        await self.complete_subtask(
                            subtask_id=sub.id,
                            results={"status": "stubbed", "subtask_type": sub.subtask_type},
                            artifacts=[],
                            credits_consumed=0,
                            api_calls_made=0,
                        )
                except Exception as e:
                    await self.fail_subtask(subtask_id=sub.id, error_details={"message": str(e), "retryable": True})

            # After attempting to start/complete eligible subtasks, emit a progress update
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.BATCH_PROGRESS,
                data={
                    "completed_subtasks": orchestration.completed_subtasks,
                    "failed_subtasks": orchestration.failed_subtasks,
                    "total_subtasks": orchestration.total_subtasks,
                },
            )

            # Check if we can move to AGGREGATING now
            await self._check_stage_advancement(orchestration.id)
        except Exception as e:
            logger.error(f"_start_eligible_subtasks failed: {e}")
    
    async def _aggregate_results(self, orchestration: ScanOrchestration):
        """Aggregate results from completed subtasks."""
        logger.info(f"Aggregating results for orchestration: {orchestration.id}")
        try:
            # Lazy import to avoid circular dependency
            from app.worker.aggregation import aggregate_scan_results
            
            # Run existing aggregation pipeline synchronously in-thread to unify execution
            # Resolve user email best-effort for aggregation logging/attribution
            user = self.db.query(User).filter(User.id == orchestration.user_id).first()
            user_email = getattr(user, "email", None) or "user@example.com"
            # Call Celery task's underlying function synchronously via .run()
            await asyncio.to_thread(
                aggregate_scan_results.run,
                user_email=user_email,
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                target_url=orchestration.target_url or "",
            )
            # Post-condition checks: ensure aggregated metrics contain catalog metadata
            try:
                metrics = self._load_scan_metrics(orchestration) or {}
                missing: list[str] = []
                if not metrics.get("catalog_version"):
                    missing.append("catalog_version")
                if not metrics.get("catalog_checksum"):
                    missing.append("catalog_checksum")
                if missing:
                    logger.warning(
                        "Aggregation post-check: missing catalog metadata",
                        extra={
                            "orchestration_id": str(orchestration.id),
                            "scan_id": orchestration.scan_id,
                            "missing": ",".join(missing),
                        },
                    )
            except Exception as chk_exc:
                logger.warning(
                    "Aggregation post-check failed",
                    exc_info=chk_exc,
                    orchestration_id=str(orchestration.id),
                    scan_id=orchestration.scan_id,
                )
        except Exception as e:
            logger.error(f"Aggregation failed in orchestrator: {e}")
            await self.transition_stage(orchestration.id, ScanStage.FAILED, reason="Aggregation failed")
            return

        # Proceed to AI enrichment stage after aggregation
        await self.transition_stage(orchestration.id, ScanStage.AI_ENRICHMENT, reason="Aggregation completed")
    
    async def _enrich_with_ai(self, orchestration: ScanOrchestration):
        """Enrich scan results with AI analysis."""
        logger.info(f"AI enrichment for orchestration: {orchestration.id}")
        # Gate enrichment by feature flag
        if not getattr(settings, "USE_VERTEX_AI_ENRICHMENT", False):
            logger.info("AI enrichment disabled via USE_VERTEX_AI_ENRICHMENT; skipping")
            # Move to next stage directly
            await self.transition_stage(orchestration.id, ScanStage.SCORING, reason="AI enrichment disabled")
            return

        # Determine provider: local LLM in DEV when USE_LOCAL_LLM is True, else Vertex/mock
        provider = "vertex-ai"
        use_local_llm = False
        try:
            if getattr(settings, "DEV_MODE", False) and getattr(settings, "USE_LOCAL_LLM", False):
                provider = "local-llm"
                use_local_llm = True
        except Exception:
            provider = "vertex-ai"

        # Build a concise prompt
        prompt = (
            "You are an SEO expert. Based on the website target and a standard SEO audit, "
            "produce a concise list of the top 5-10 prioritized actions with justifications. "
            "Focus on schema gaps, PSI opportunities, internal linking, and authority signals.\n\n"
            f"Target URL: {orchestration.target_url}\n"
            f"Scan Type: {orchestration.scan_type}\n"
            "Output JSON with fields: actions:[{title, rationale, pillar, difficulty, impact}]."
        )

        text = ""
        error: Optional[str] = None
        
        # Use local LLM in dev mode, Vertex AI in production
        if use_local_llm:
            try:
                import httpx
                rag_api_url = getattr(settings, "RAG_API_URL", "http://rag-api:8000")
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        f"{rag_api_url}/v1/generate",
                        json={
                            "prompt": prompt,
                            "max_tokens": 800,
                            "temperature": 0.7
                        }
                    )
                    response.raise_for_status()
                    text = response.json().get("text", "")
            except Exception as e:
                error = f"Local LLM failed: {str(e)}"
                logger.warning(error)
        else:
            # Call Vertex AI provider
            try:
                ai = VertexAIService()
                text = await ai.generate_text(prompt=prompt, max_tokens=800)
            except Exception as e:
                error = str(e)

        # Emit SSE with provider info
        try:
            if error:
                await self._emit_scan_event(
                    project_id=orchestration.project_id,
                    scan_id=orchestration.scan_id,
                    event_type=SSEEventType.AI_ERROR,
                    data={
                        "provider": provider,
                        "error": error[:300],
                    },
                )
            else:
                await self._emit_scan_event(
                    project_id=orchestration.project_id,
                    scan_id=orchestration.scan_id,
                    event_type=SSEEventType.AI_RESPONSE_READY,
                    data={
                        "provider": provider,
                        "preview": (text or "")[:400],
                    },
                )
        except Exception:
            # Do not fail enrichment on SSE issues
            pass

        # Persist minimal artifact metadata for auditability (optional storage_uri)
        try:
            from app.crud import scan_orchestration as scan_crud  # local import to avoid cycles
            scan_crud.create_artifact(
                db=self.db,
                orchestration_id=orchestration.id,
                artifact_type="ai_enrichment",
                artifact_name="prioritized_actions",
                artifact_key=f"enrichment-{orchestration.scan_id}",
                subtask_id=None,
                file_path=None,
                file_size_bytes=None,
                mime_type="application/json",
                storage_uri=None,
                artifact_metadata={
                    "provider": provider,
                    "text_length": len(text or ""),
                    "had_error": bool(error),
                },
                tags=["dcs-acs", "ai"],
            )
        except Exception:
            # Best-effort persistence; ignore failures
            pass

        # Proceed to scoring regardless of AI success
        await self.transition_stage(orchestration.id, ScanStage.SCORING, reason=("AI enrichment completed" if not error else "AI enrichment skipped/fallback"))
    
    async def _calculate_scores(self, orchestration: ScanOrchestration):
        """Calculate final scores and metrics."""
        logger.info(f"Calculating scores for orchestration: {orchestration.id}")
        
        # Dispatch scoring worker
        from app.worker.scoring import calculate_final_scores
        try:
            calculate_final_scores.delay(
                scan_id=orchestration.scan_id,
                project_id=orchestration.project_id
            )
            logger.info(f"Dispatched scoring worker for scan {orchestration.scan_id}")
        except Exception as e:
            logger.error(f"Failed to dispatch scoring worker: {e}")
            await self.transition_stage(
                orchestration.id,
                ScanStage.FAILED,
                reason="Failed to dispatch scoring worker"
            )
    
    async def _finalize_orchestration(self, orchestration: ScanOrchestration):
        """Finalize the orchestration and clean up resources."""
        logger.info(f"Finalizing orchestration: {orchestration.id}")
        try:
            # Commit reserved credits on successful completion
            if orchestration.reservation_key:
                await self.credit_service.commit_credits(
                    user_id=orchestration.user_id,
                    reservation_key=orchestration.reservation_key,
                )
            # Record consumed credits as estimated for now (future: compute actuals from subtasks)
            consumed = orchestration.estimated_credits or 0
            scan_crud.update_orchestration(
                db=self.db,
                orchestration_id=orchestration.id,
                update_data={"consumed_credits": consumed}
            )

            # Emit budget update after commit
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.BUDGET_UPDATED,
                data={
                    "reserved_credits": 0,
                    "consumed_credits": consumed,
                }
            )
        except Exception as e:
            logger.warning(f"Finalize orchestration budget commit failed: {e}")
    
    async def _check_subtask_dependencies(self, subtask: ScanSubtask) -> bool:
        """Check if subtask dependencies are satisfied."""
        if not subtask.depends_on:
            return True
        
        # Check if all dependent subtasks are completed
        for dep_key in subtask.depends_on:
            dep_subtask = scan_crud.get_subtask_by_key(
                self.db, subtask.orchestration_id, dep_key
            )
            if not dep_subtask or dep_subtask.status != SubtaskStatus.COMPLETED:
                return False
        
        return True
    
    async def _update_orchestration_progress(self, orchestration_id: uuid.UUID):
        """Update orchestration progress based on subtask completion."""
        orchestration = scan_crud.get_orchestration(self.db, orchestration_id)
        if not orchestration:
            return
        # Enforce subtask timeouts before computing latest progress
        try:
            self._enforce_subtask_timeouts(orchestration)
        except Exception as e:
            logger.warning("Failed to enforce subtask timeouts", exc_info=e)
        # Weighted progress by estimated credits (fallback to count-based)
        try:
            # Fetch all subtasks for this orchestration
            subtasks = scan_crud.get_orchestration_subtasks(self.db, orchestration_id)
            credit_estimates = 0
            credit_done = 0

            for sub in subtasks:
                # Reuse estimator on a singleton plan to determine weight
                plan_item = {"type": sub.subtask_type, "config": (sub.subtask_config or {})}
                est = self._estimate_credits([plan_item])
                est = max(1, int(est))  # avoid zero-weight
                credit_estimates += est
                if sub.status in (SubtaskStatus.COMPLETED, SubtaskStatus.FAILED):
                    credit_done += est

            if credit_estimates > 0:
                progress = (credit_done / credit_estimates) * 100.0
            else:
                # Fallback to count-based when no estimates are available
                completed_count = scan_crud.count_completed_subtasks(self.db, orchestration_id)
                failed_count = scan_crud.count_failed_subtasks(self.db, orchestration_id)
                total = orchestration.total_subtasks or 0
                progress = (completed_count / total) * 100 if total > 0 else 0
            # Clamp to <100 until COMPLETED
            if orchestration.current_stage != ScanStage.COMPLETED and progress >= 100.0:
                progress = 99.0
            # Always update counters for UI/debugging
            completed_count = scan_crud.count_completed_subtasks(self.db, orchestration_id)
            failed_count = scan_crud.count_failed_subtasks(self.db, orchestration_id)

            scan_crud.update_orchestration(
                db=self.db,
                orchestration_id=orchestration_id,
                update_data={
                    "completed_subtasks": completed_count,
                    "failed_subtasks": failed_count,
                    "progress_percentage": progress,
                },
            )
            # Emit progress SSE
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.PROGRESS_UPDATE,
                data={"progress": progress,
                      "completed_subtasks": completed_count,
                      "failed_subtasks": failed_count,
                      "total_subtasks": orchestration.total_subtasks}
            )
        except Exception as e:
            logger.warning("Weighted progress update failed; using count-based", exc_info=e)
            completed_count = scan_crud.count_completed_subtasks(self.db, orchestration_id)
            failed_count = scan_crud.count_failed_subtasks(self.db, orchestration_id)
            total = orchestration.total_subtasks or 0
            progress = (completed_count / total) * 100 if total > 0 else 0
            # Clamp to <100 until COMPLETED
            if orchestration.current_stage != ScanStage.COMPLETED and progress >= 100.0:
                progress = 99.0
            scan_crud.update_orchestration(
                db=self.db,
                orchestration_id=orchestration_id,
                update_data={
                    "completed_subtasks": completed_count,
                    "failed_subtasks": failed_count,
                    "progress_percentage": progress,
                },
            )
            try:
                await self._emit_scan_event(
                    project_id=orchestration.project_id,
                    scan_id=orchestration.scan_id,
                    event_type=SSEEventType.PROGRESS_UPDATE,
                    data={"progress": progress,
                          "completed_subtasks": completed_count,
                          "failed_subtasks": failed_count,
                          "total_subtasks": orchestration.total_subtasks}
                )
            except Exception:
                pass

    def _enforce_subtask_timeouts(self, orchestration: ScanOrchestration) -> None:
        """Fail RUNNING subtasks that exceeded timeout_minutes.

        Best-effort guardrail to prevent stuck orchestrations without external signals.
        """
        try:
            subtasks = scan_crud.get_orchestration_subtasks(self.db, orchestration.id)
        except Exception:
            return
        now = datetime.utcnow()
        for sub in subtasks:
            try:
                if sub.status != SubtaskStatus.RUNNING:
                    continue
                # Missing or zero timeout -> skip
                tmin = int(getattr(sub, "timeout_minutes", 0) or 0)
                if tmin <= 0:
                    continue
                started_at = getattr(sub, "started_at", None)
                if not started_at:
                    continue
                if now - started_at > timedelta(minutes=tmin):
                    # Mark as failed with timeout code
                    scan_crud.fail_subtask(
                        db=self.db,
                        subtask_id=sub.id,
                        error_details={"code": "TIMEOUT", "message": f"Subtask exceeded {tmin} minutes"},
                    )
                    scan_crud.create_stage_log(
                        db=self.db,
                        orchestration_id=orchestration.id,
                        to_stage=orchestration.current_stage,
                        event_type="subtask_timeout",
                        subtask_id=sub.id,
                        message=f"Subtask timed out after {tmin} minutes: {sub.subtask_name}",
                    )
            except Exception:
                # Continue on individual subtask errors
                continue
    
    async def _check_stage_advancement(self, orchestration_id: uuid.UUID):
        """Check if orchestration should advance to next stage."""
        orchestration = scan_crud.get_orchestration(self.db, orchestration_id)
        if not orchestration:
            return
        
        if orchestration.current_stage == ScanStage.RUNNING_SUBTASKS:
            # Check if all subtasks are completed
            if orchestration.completed_subtasks + orchestration.failed_subtasks >= orchestration.total_subtasks:
                await self.transition_stage(
                    orchestration_id,
                    ScanStage.AGGREGATING,
                    reason="All subtasks completed"
                )
        elif orchestration.current_stage == ScanStage.SCORING:
            # Detect if scoring finished by checking scan_result metrics
            try:
                sr = scan_result_crud.get_by_scan(
                    db=self.db,
                    project_id=orchestration.project_id,
                    scan_id=orchestration.scan_id,
                    page_id=None,
                )
                metrics = getattr(sr, "metrics_json", None) if sr else None
                if isinstance(metrics, dict) and (
                    metrics.get("scoring_timestamp") or metrics.get("final_dcs_score") or metrics.get("final_acs_score")
                ):
                    await self.transition_stage(
                        orchestration_id,
                        ScanStage.COMPLETED,
                        reason="Scoring completed"
                    )
            except Exception:
                # If unable to read metrics, do nothing; the bridge may recheck later
                pass
    
    async def _check_orchestration_failure(self, orchestration_id: uuid.UUID):
        """Check if orchestration should be marked as failed."""
        orchestration = scan_crud.get_orchestration(self.db, orchestration_id)
        if not orchestration:
            return
        
        # Fail if too many critical subtasks failed
        critical_failures = scan_crud.count_critical_failed_subtasks(self.db, orchestration_id)
        if critical_failures > 0:  # Any critical failure causes orchestration failure
            await self.transition_stage(
                orchestration_id,
                ScanStage.FAILED,
                reason="Critical subtask failures"
            )
    
    async def _emit_scan_event(
        self,
        project_id: int,
        scan_id: str,
        event_type: SSEEventType,
        data: Dict[str, Any]
    ):
        """Emit SSE event for scan orchestration updates."""
        try:
            await self.sse_manager.publish_event(
                project_id=project_id,
                event_type=event_type,
                data={
                    "scan_id": scan_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    **data
                }
            )
        except Exception as e:
            logger.warning(f"Failed to emit SSE event: {str(e)}")

    async def get_scan_orchestration(self, scan_id: str) -> Optional[ScanOrchestration]:
        """Return orchestration by scan_id."""
        try:
            return scan_crud.get_orchestration_by_scan_id(self.db, scan_id)
        except Exception:
            return None

    async def cancel_scan(self, scan_id: str, reason: str = "User requested") -> bool:
        """Attempt to cancel a running orchestration and refund residual credits."""
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(self.db, scan_id)
            if not orchestration:
                return False
            if orchestration.current_stage in [ScanStage.COMPLETED, ScanStage.FAILED, ScanStage.CANCELED]:
                return False

            # Transition to canceled
            await self.transition_stage(orchestration.id, ScanStage.CANCELED, reason=reason)

            # Attempt to refund any reserved but unused credits
            try:
                if orchestration.reservation_key:
                    await self.credit_service.refund_credits(
                        user_id=orchestration.user_id,
                        reservation_key=orchestration.reservation_key
                    )
            except Exception as e:
                logger.warning(f"Refund on cancel failed for scan {scan_id}: {e}")

            # Emit canceled event explicitly
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.SCAN_CANCELED,
                data={
                    "orchestration_id": str(orchestration.id),
                    "reason": reason,
                }
            )
            # Emit budget update after refund
            await self._emit_scan_event(
                project_id=orchestration.project_id,
                scan_id=orchestration.scan_id,
                event_type=SSEEventType.BUDGET_UPDATED,
                data={
                    "reserved_credits": 0,
                    "consumed_credits": orchestration.consumed_credits or 0,
                }
            )
            return True
        except Exception as e:
            logger.error(f"Failed to cancel scan {scan_id}: {e}")
            return False
    
    async def advance_stage(self, scan_id: str, stage_data: Optional[Dict[str, Any]] = None) -> bool:
        """Advance scan to next stage based on current stage."""
        try:
            orchestration = scan_crud.get_orchestration_by_scan_id(self.db, scan_id)
            if not orchestration:
                return False
            
            # Determine next stage
            next_stage = self._get_next_stage(orchestration.current_stage)
            if not next_stage:
                return False
            
            # Transition to next stage
            await self.transition_stage(orchestration.id, next_stage, reason="Auto-advancement")
            return True
        except Exception as e:
            logger.error(f"Failed to advance stage for scan {scan_id}: {e}")
            return False
    
    def _get_next_stage(self, current_stage: str) -> Optional[ScanStage]:
        """Get the next stage in the workflow."""
        try:
            if not isinstance(current_stage, ScanStage):
                current_stage = ScanStage(str(current_stage))
        except Exception:
            return None
        stage_flow = {
            ScanStage.QUEUED: ScanStage.RESERVING_CREDITS,
            ScanStage.RESERVING_CREDITS: ScanStage.RUNNING_SUBTASKS,
            ScanStage.RUNNING_SUBTASKS: ScanStage.AGGREGATING,
            ScanStage.AGGREGATING: ScanStage.AI_ENRICHMENT,
            ScanStage.AI_ENRICHMENT: ScanStage.SCORING,
            ScanStage.SCORING: ScanStage.COMPLETED,
        }
        return stage_flow.get(current_stage)
    
    async def get_project_scans(self, project_id: int, limit: int = 50) -> List[ScanOrchestration]:
        """Get scans for a project."""
        try:
            return scan_crud.get_user_orchestrations(
                self.db,
                user_id=None,  # Filter by project only
                project_id=project_id,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Failed to get project scans: {e}")
            return []




