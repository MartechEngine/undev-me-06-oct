import asyncio
import secrets
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..models.content_repurpose import ContentRepurposingJob, RepurposeOutput, RepurposeTemplate, RepurposeJobStatus
from ..schemas.content_repurpose import ContentRepurposingJobCreate
from ..services.credit_service import CreditService
from ..core.sse_manager import SSEManager

logger = logging.getLogger(__name__)


class ContentRepurposeService:
    """Service for managing content repurposing jobs with 7-stage orchestration."""
    
    def __init__(self, db: Session, credit_service: CreditService, sse_manager: SSEManager):
        self.db = db
        self.credit_service = credit_service
        self.sse_manager = sse_manager
    
    def create_repurposing_job(self, project_id: int, user_id: int, job_in: ContentRepurposingJobCreate) -> ContentRepurposingJob:
        """Create a new content repurposing job with 7-stage orchestration."""
        # Create job record
        job = ContentRepurposingJob(
            project_id=project_id,
            user_id=user_id,
            title=job_in.title,
            source_content=job_in.source_content,
            source_type=job_in.source_type,
            target_outputs=job_in.target_outputs,
            total_outputs=len(job_in.target_outputs),
            status=RepurposeJobStatus.QUEUED.value
        )
        
        self.db.add(job)
        self.db.flush()  # Get the ID
        
        # Generate correlation ID for SSE tracking
        job.correlation_id = f"repurpose_{job.id}_{secrets.token_hex(8)}"
        
        # Estimate credits
        estimated_credits = self._estimate_credits(job_in.source_content, job_in.target_outputs)
        job.estimated_credits = estimated_credits
        
        self.db.commit()
        self.db.refresh(job)
        
        # Start async processing
        asyncio.create_task(self._process_job_async(job.id))
        
        return job
    
    async def _process_job_async(self, job_id: int):
        """Process job through 7-stage orchestration."""
        # Create new DB session for async processing
        from app.db.session import SessionLocal
        db = SessionLocal()
        
        try:
            job = db.query(ContentRepurposingJob).filter(ContentRepurposingJob.id == job_id).first()
            if not job:
                logger.error(f"Job {job_id} not found")
                return
            
            # Import CRUD here to avoid circular imports
            from ..crud.content_repurpose import ContentRepurposeCRUD
            crud = ContentRepurposeCRUD(db)
            
            # Execute 7-stage orchestration
            await self._stage_reserve_credits(job, crud)
            await self._stage_run_subtasks(job, crud)
            await self._stage_aggregate_results(job, crud)
            await self._stage_ai_enrichment(job, crud)
            await self._stage_scoring(job, crud)
            await self._stage_complete(job, crud)
            
        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}")
            await self._handle_job_failure(job_id, str(e), db)
        finally:
            db.close()
    
    async def _stage_reserve_credits(self, job: ContentRepurposingJob, crud):
        """Stage 1: Reserve credits for the job."""
        job.started_at = datetime.utcnow()
        crud.update_job_status(job.id, RepurposeJobStatus.RESERVING_CREDITS, started_at=job.started_at)
        
        await self._send_sse_event(job, "STAGE_CHANGED", {
            "stage": "reserving_credits",
            "message": "Reserving credits for content generation"
        })
        
        # Reserve credits (await and pass project context for SSE parity)
        reservation_key = await self.credit_service.reserve_credits(
            user_id=job.user_id,
            amount=int(job.estimated_credits or 0),
            purpose=f"Content repurpose job {job.id}",
            ttl_seconds=7200,
            project_id=job.project_id,
            meta={"job_id": job.id, "job_type": "content_repurpose"},
        )
        
        job.credit_reservation_id = reservation_key
        crud.update_job_status(job.id, RepurposeJobStatus.RESERVING_CREDITS, credit_reservation_id=reservation_key)
        
        await asyncio.sleep(0.5)  # Simulate processing time
    
    async def _stage_run_subtasks(self, job: ContentRepurposingJob, crud):
        """Stage 2: Generate content outputs."""
        crud.update_job_status(job.id, RepurposeJobStatus.RUNNING_SUBTASKS)
        
        await self._send_sse_event(job, "STAGE_CHANGED", {
            "stage": "running_subtasks",
            "message": f"Generating {job.total_outputs} content outputs"
        })
        
        total_credits_used = 0
        
        for i, output_config in enumerate(job.target_outputs):
            try:
                # Generate single output
                output = await self._generate_single_output(job, output_config, i, crud)
                total_credits_used += output.credits_used
                job.completed_outputs += 1
                
                # Send progress update
                await self._send_sse_event(job, "REPURPOSE_PROGRESS", {
                    "completed": job.completed_outputs,
                    "total": job.total_outputs,
                    "current_output": output.output_type,
                    "credits_used": total_credits_used
                })
                
                crud.update_job_status(job.id, RepurposeJobStatus.RUNNING_SUBTASKS, completed_outputs=job.completed_outputs)
                await asyncio.sleep(0.5)  # Simulate processing time
                
            except Exception as e:
                logger.error(f"Failed to generate output {i}: {e}")
                job.failed_outputs += 1
                crud.update_job_status(job.id, RepurposeJobStatus.RUNNING_SUBTASKS, failed_outputs=job.failed_outputs)
        
        job.consumed_credits = total_credits_used
        crud.update_job_status(job.id, RepurposeJobStatus.RUNNING_SUBTASKS, consumed_credits=total_credits_used)
    
    async def _stage_aggregate_results(self, job: ContentRepurposingJob, crud):
        """Stage 3: Aggregate and organize results."""
        crud.update_job_status(job.id, RepurposeJobStatus.AGGREGATING)
        
        await self._send_sse_event(job, "STAGE_CHANGED", {
            "stage": "aggregating",
            "message": "Organizing generated content"
        })
        
        # Get all outputs for this job
        outputs = crud.list_outputs_for_job(job.id)
        
        # Create generation summary
        # Handle None quality_score gracefully
        quality_scores = [o.quality_score or 0 for o in outputs]
        job.generation_summary = {
            "total_outputs": len(outputs),
            "successful_outputs": job.completed_outputs,
            "failed_outputs": job.failed_outputs,
            "total_credits": job.consumed_credits,
            "avg_word_count": (sum(o.word_count or 0 for o in outputs) / max(len(outputs), 1)) if outputs else 0,
            "avg_quality_score": (sum(quality_scores) / max(len(outputs), 1)) if outputs else 0
        }
        
        crud.update_job_status(job.id, RepurposeJobStatus.AGGREGATING, generation_summary=job.generation_summary)
        await asyncio.sleep(0.3)
    
    async def _stage_ai_enrichment(self, job: ContentRepurposingJob, crud):
        """Stage 4: AI enrichment and optimization."""
        crud.update_job_status(job.id, RepurposeJobStatus.AI_ENRICHMENT)
        
        await self._send_sse_event(job, "STAGE_CHANGED", {
            "stage": "ai_enrichment",
            "message": "Enhancing content with AI insights"
        })
        
        # Mock AI enrichment - in production, this would call AI services
        await asyncio.sleep(0.5)
    
    async def _stage_scoring(self, job: ContentRepurposingJob, crud):
        """Stage 5: Quality scoring and analysis."""
        crud.update_job_status(job.id, RepurposeJobStatus.SCORING)
        
        await self._send_sse_event(job, "STAGE_CHANGED", {
            "stage": "scoring",
            "message": "Analyzing content quality"
        })
        
        # Calculate overall job score
        outputs = crud.list_outputs_for_job(job.id)
        if outputs:
            overall_score = sum((o.quality_score or 0) for o in outputs) / len(outputs)
            # Persist in generation_summary for transparency
            summary = job.generation_summary or {}
            summary.update({"overall_score": overall_score})
            crud.update_job_status(job.id, RepurposeJobStatus.SCORING, generation_summary=summary)
        
        await asyncio.sleep(0.3)
    
    async def _stage_complete(self, job: ContentRepurposingJob, crud):
        """Stage 6: Complete the job."""
        job.completed_at = datetime.utcnow()
        crud.update_job_status(job.id, RepurposeJobStatus.COMPLETED, completed_at=job.completed_at)
        
        # Commit credits
        if job.credit_reservation_id:
            await self.credit_service.commit_credits(
                user_id=job.user_id,
                reservation_key=job.credit_reservation_id,
            )
        
        await self._send_sse_event(job, "REPURPOSE_COMPLETED", {
            "stage": "completed",
            "message": "Content repurposing completed successfully",
            "outputs_generated": job.completed_outputs,
            "credits_used": job.consumed_credits
        })
    
    async def _handle_job_failure(self, job_id: int, error_message: str, db: Session):
        """Handle job failure with proper cleanup."""
        from ..crud.content_repurpose import ContentRepurposeCRUD
        crud = ContentRepurposeCRUD(db)
        
        job = crud.get_job(job_id)
        if not job:
            return
        
        job.status = RepurposeJobStatus.FAILED.value
        job.completed_at = datetime.utcnow()
        job.error_message = error_message
        
        crud.update_job_status(job_id, RepurposeJobStatus.FAILED, completed_at=job.completed_at, error_message=error_message)
        
        # Release credit reservation
        if job.credit_reservation_id:
            await self.credit_service.refund_credits(
                user_id=job.user_id,
                reservation_key=job.credit_reservation_id,
            )
        
        await self._send_sse_event(job, "REPURPOSE_FAILED", {
            "stage": "failed",
            "message": f"Job failed: {error_message}",
            "error": error_message
        })
    
    async def _generate_single_output(self, job: ContentRepurposingJob, output_config: Dict[str, Any], index: int, crud) -> RepurposeOutput:
        """Generate a single content output."""
        output_type = output_config.get("type")
        target_platform = output_config.get("platform", "general")
        tone = output_config.get("tone", "professional")
        
        # Mock content generation - in production, this would call AI services
        mock_content = self._generate_mock_content(job.source_content, output_type, tone)
        
        # Calculate credits used
        credits_used = self._calculate_output_credits(output_type, len(mock_content))
        
        # Create output record
        output_data = {
            "output_type": output_type,
            "title": f"{output_type.replace('_', ' ').title()} {index + 1}",
            "content": mock_content,
            "target_platform": target_platform,
            "tone": tone,
            "word_count": len(mock_content.split()),
            "character_count": len(mock_content),
            "credits_used": credits_used,
            "quality_score": 0.85 + (index % 3) * 0.05  # Mock quality score
        }
        
        return crud.create_output(job.id, output_data)
    
    async def _send_sse_event(self, job: ContentRepurposingJob, event_type: str, data: Dict[str, Any]):
        """Send SSE event for job updates."""
        event_data = {
            "job_id": job.id,
            **data
        }
        
        await self.sse_manager.publish_event_to_user(
            user_id=job.user_id,
            event_type=event_type,
            data=event_data,
            correlation_id=job.correlation_id
        )

    # Query helpers for endpoints
    def get_jobs_for_project(self, project_id: int) -> List[ContentRepurposingJob]:
        return self.db.query(ContentRepurposingJob).filter(
            ContentRepurposingJob.project_id == project_id
        ).order_by(ContentRepurposingJob.created_at.desc()).all()

    def get_job(self, job_id: int) -> Optional[ContentRepurposingJob]:
        return self.db.query(ContentRepurposingJob).filter(ContentRepurposingJob.id == job_id).first()

    def estimate_credits(self, user_id: int, source_content: str, target_outputs: List[Dict[str, Any]]) -> Dict[str, Any]:
        estimated = self._estimate_credits(source_content, target_outputs)
        # Simple breakdown by output type count
        breakdown: Dict[str, float] = {}
        content_length = len(source_content)
        for cfg in target_outputs:
            t = cfg.get("type", "social_post")
            breakdown.setdefault(t, 0.0)
            breakdown[t] += self._calculate_output_credits(t, content_length)
        # Fetch available credits
        available = self.credit_service.get_balance(user_id)
        can_afford = available >= estimated
        return {
            "estimated_credits": estimated,
            "breakdown": breakdown,
            "can_afford": can_afford,
            "available_credits": available,
        }
    
    def _estimate_credits(self, source_content: str, target_outputs: List[Dict[str, Any]]) -> float:
        """Estimate credits needed for the repurposing job."""
        base_credits = 0
        content_length = len(source_content)
        
        for output_config in target_outputs:
            output_type = output_config.get("type", "social_post")
            base_credits += self._calculate_output_credits(output_type, content_length)
        
        # Add 20% buffer for processing overhead
        return base_credits * 1.2
    
    def _calculate_output_credits(self, output_type: str, content_length: int) -> float:
        """Calculate credits for a specific output type."""
        # Base credits by output type complexity
        base_credits_map = {
            "social_post": 0.5,
            "email_subject": 0.3,
            "email_body": 1.0,
            "ad_copy": 0.8,
            "blog_post": 2.0,
            "video_script": 1.5,
            "press_release": 2.5,
            "newsletter": 1.8
        }
        
        base_credits = base_credits_map.get(output_type, 1.0)
        
        # Adjust for content length
        length_multiplier = max(1.0, content_length / 500)
        
        return base_credits * length_multiplier
    
    def _generate_mock_content(self, source_content: str, output_type: str, tone: str) -> str:
        """Generate mock content for development/testing."""
        templates = {
            "social_post": f"🚀 Exciting insights from our latest content! {source_content[:100]}... #ContentMarketing #DigitalStrategy",
            "email_subject": f"Don't Miss: Key Insights on {source_content[:30]}...",
            "email_body": f"Hi there!\n\nWe wanted to share some valuable insights with you:\n\n{source_content[:200]}...\n\nBest regards,\nThe Team",
            "ad_copy": f"Discover the secrets behind {source_content[:50]}... Learn more today!",
            "blog_post": f"# Understanding {source_content[:30]}...\n\n{source_content[:300]}...\n\n## Key Takeaways\n\n- Important insight 1\n- Important insight 2\n- Important insight 3",
            "video_script": f"[INTRO]\nWelcome back to our channel! Today we're discussing {source_content[:50]}...\n\n[MAIN CONTENT]\n{source_content[:200]}...\n\n[OUTRO]\nThanks for watching!",
            "press_release": f"FOR IMMEDIATE RELEASE\n\n{source_content[:50]} - New Developments\n\n{source_content[:300]}...\n\nFor more information, contact...",
            "newsletter": f"Newsletter Update\n\n{source_content[:200]}...\n\nStay tuned for more updates!"
        }
        
        base_content = templates.get(output_type, f"Repurposed content: {source_content[:100]}...")
        
        # Adjust tone
        if tone == "casual":
            base_content = base_content.replace("insights", "cool stuff").replace("valuable", "awesome")
        elif tone == "formal":
            base_content = base_content.replace("Hi there!", "Dear Valued Reader,")
        
        return base_content
