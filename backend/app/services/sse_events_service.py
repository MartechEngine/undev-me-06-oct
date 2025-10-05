"""
SSE Events Service

Provides Server-Sent Events for real-time updates:
- Bulk action progress events
- Crawl status updates
- LLM.txt generation progress
- Schema validation feedback
- Scan comparison updates
"""
from typing import Dict, Any, Optional, AsyncGenerator
from datetime import datetime, timezone
import asyncio
import json

from app.core.sse_manager import sse_manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class SSEEventsService:
    """Service for managing SSE events across different modules."""
    
    @staticmethod
    async def emit_bulk_action_progress(
        project_id: int,
        action_id: str,
        total_items: int,
        processed_items: int,
        status: str = "in_progress",
        current_item: Optional[str] = None,
        error: Optional[str] = None
    ):
        """
        Emit bulk action progress event.
        
        Args:
            project_id: Project ID
            action_id: Bulk action ID
            total_items: Total number of items
            processed_items: Number of items processed
            status: Action status (in_progress, completed, failed)
            current_item: Currently processing item
            error: Error message if failed
        """
        progress_percentage = (processed_items / total_items * 100) if total_items > 0 else 0
        
        event_data = {
            "event_type": "BULK_ACTION_PROGRESS",
            "project_id": project_id,
            "action_id": action_id,
            "total_items": total_items,
            "processed_items": processed_items,
            "progress_percentage": round(progress_percentage, 2),
            "status": status,
            "current_item": current_item,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="BULK_ACTION_PROGRESS",
            data=event_data
        )
        
        logger.info(f"Bulk action progress: {action_id} - {processed_items}/{total_items}")
    
    @staticmethod
    async def emit_crawl_status(
        project_id: int,
        crawl_id: str,
        status: str,
        pages_discovered: int = 0,
        pages_crawled: int = 0,
        current_url: Optional[str] = None,
        errors: int = 0
    ):
        """
        Emit crawl status update event.
        
        Args:
            project_id: Project ID
            crawl_id: Crawl session ID
            status: Crawl status (starting, crawling, completed, failed)
            pages_discovered: Total pages discovered
            pages_crawled: Pages successfully crawled
            current_url: Currently crawling URL
            errors: Number of errors encountered
        """
        event_data = {
            "event_type": "CRAWL_STATUS",
            "project_id": project_id,
            "crawl_id": crawl_id,
            "status": status,
            "pages_discovered": pages_discovered,
            "pages_crawled": pages_crawled,
            "current_url": current_url,
            "errors": errors,
            "progress_percentage": round((pages_crawled / pages_discovered * 100) if pages_discovered > 0 else 0, 2),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="CRAWL_STATUS",
            data=event_data
        )
        
        logger.info(f"Crawl status: {crawl_id} - {status} - {pages_crawled}/{pages_discovered}")
    
    @staticmethod
    async def emit_llm_txt_generation_progress(
        project_id: int,
        generation_id: str,
        status: str,
        stage: str,
        progress_percentage: float = 0,
        content_preview: Optional[str] = None,
        error: Optional[str] = None
    ):
        """
        Emit LLM.txt generation progress event.
        
        Args:
            project_id: Project ID
            generation_id: Generation session ID
            status: Generation status (analyzing, generating, validating, completed, failed)
            stage: Current stage description
            progress_percentage: Overall progress (0-100)
            content_preview: Preview of generated content
            error: Error message if failed
        """
        event_data = {
            "event_type": "LLM_TXT_GENERATION",
            "project_id": project_id,
            "generation_id": generation_id,
            "status": status,
            "stage": stage,
            "progress_percentage": round(progress_percentage, 2),
            "content_preview": content_preview,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="LLM_TXT_GENERATION",
            data=event_data
        )
        
        logger.info(f"LLM.txt generation: {generation_id} - {status} - {stage}")
    
    @staticmethod
    async def emit_schema_validation_feedback(
        project_id: int,
        validation_id: str,
        schema_type: str,
        is_valid: bool,
        errors: list = None,
        warnings: list = None,
        completeness_score: float = 0
    ):
        """
        Emit real-time schema validation feedback.
        
        Args:
            project_id: Project ID
            validation_id: Validation session ID
            schema_type: Type of schema being validated
            is_valid: Whether schema is valid
            errors: List of validation errors
            warnings: List of validation warnings
            completeness_score: Completeness score (0-100)
        """
        event_data = {
            "event_type": "SCHEMA_VALIDATION",
            "project_id": project_id,
            "validation_id": validation_id,
            "schema_type": schema_type,
            "is_valid": is_valid,
            "errors": errors or [],
            "warnings": warnings or [],
            "completeness_score": round(completeness_score, 2),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="SCHEMA_VALIDATION",
            data=event_data
        )
        
        logger.info(f"Schema validation: {validation_id} - {schema_type} - Valid: {is_valid}")
    
    @staticmethod
    async def emit_scan_comparison_update(
        project_id: int,
        comparison_id: str,
        scan_1_id: str,
        scan_2_id: str,
        status: str,
        stage: str = "comparing",
        metrics_compared: int = 0,
        total_metrics: int = 0,
        delta_summary: Optional[Dict[str, Any]] = None
    ):
        """
        Emit scan comparison progress update.
        
        Args:
            project_id: Project ID
            comparison_id: Comparison session ID
            scan_1_id: First scan ID
            scan_2_id: Second scan ID
            status: Comparison status (comparing, completed, failed)
            stage: Current comparison stage
            metrics_compared: Number of metrics compared
            total_metrics: Total metrics to compare
            delta_summary: Summary of deltas found
        """
        progress_percentage = (metrics_compared / total_metrics * 100) if total_metrics > 0 else 0
        
        event_data = {
            "event_type": "SCAN_COMPARISON",
            "project_id": project_id,
            "comparison_id": comparison_id,
            "scan_1_id": scan_1_id,
            "scan_2_id": scan_2_id,
            "status": status,
            "stage": stage,
            "metrics_compared": metrics_compared,
            "total_metrics": total_metrics,
            "progress_percentage": round(progress_percentage, 2),
            "delta_summary": delta_summary,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="SCAN_COMPARISON",
            data=event_data
        )
        
        logger.info(f"Scan comparison: {comparison_id} - {status} - {stage}")
    
    @staticmethod
    async def stream_bulk_action_events(
        project_id: int,
        action_id: str
    ) -> AsyncGenerator[str, None]:
        """
        Stream bulk action events to client.
        
        Args:
            project_id: Project ID
            action_id: Action ID to stream
            
        Yields:
            SSE formatted event strings
        """
        channel = f"project_{project_id}_action_{action_id}"
        
        # Subscribe to action-specific events
        async for event in sse_manager.subscribe(channel):
            if event.get("action_id") == action_id:
                yield f"data: {json.dumps(event)}\n\n"
                
                # Stop streaming when action completes
                if event.get("status") in ["completed", "failed"]:
                    break
    
    @staticmethod
    async def stream_crawl_events(
        project_id: int,
        crawl_id: str
    ) -> AsyncGenerator[str, None]:
        """
        Stream crawl status events to client.
        
        Args:
            project_id: Project ID
            crawl_id: Crawl ID to stream
            
        Yields:
            SSE formatted event strings
        """
        channel = f"project_{project_id}_crawl_{crawl_id}"
        
        async for event in sse_manager.subscribe(channel):
            if event.get("crawl_id") == crawl_id:
                yield f"data: {json.dumps(event)}\n\n"
                
                if event.get("status") in ["completed", "failed"]:
                    break
    
    @staticmethod
    async def emit_generic_progress(
        project_id: int,
        task_id: str,
        task_type: str,
        progress_percentage: float,
        message: str,
        status: str = "in_progress",
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Emit generic progress event for any task.
        
        Args:
            project_id: Project ID
            task_id: Task identifier
            task_type: Type of task
            progress_percentage: Progress (0-100)
            message: Progress message
            status: Task status
            metadata: Additional metadata
        """
        event_data = {
            "event_type": "TASK_PROGRESS",
            "project_id": project_id,
            "task_id": task_id,
            "task_type": task_type,
            "progress_percentage": round(progress_percentage, 2),
            "message": message,
            "status": status,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await sse_manager.send_event(
            channel=f"project_{project_id}",
            event_type="TASK_PROGRESS",
            data=event_data
        )


class BulkActionProgressTracker:
    """Helper class to track and emit bulk action progress."""
    
    def __init__(self, project_id: int, action_id: str, total_items: int):
        self.project_id = project_id
        self.action_id = action_id
        self.total_items = total_items
        self.processed_items = 0
        self.errors = []
    
    async def update(self, item_id: str, success: bool = True, error: Optional[str] = None):
        """Update progress for a single item."""
        self.processed_items += 1
        
        if not success and error:
            self.errors.append({"item_id": item_id, "error": error})
        
        status = "in_progress"
        if self.processed_items >= self.total_items:
            status = "completed" if len(self.errors) == 0 else "completed_with_errors"
        
        await SSEEventsService.emit_bulk_action_progress(
            project_id=self.project_id,
            action_id=self.action_id,
            total_items=self.total_items,
            processed_items=self.processed_items,
            status=status,
            current_item=item_id,
            error=error
        )
    
    async def complete(self, success: bool = True):
        """Mark action as complete."""
        await SSEEventsService.emit_bulk_action_progress(
            project_id=self.project_id,
            action_id=self.action_id,
            total_items=self.total_items,
            processed_items=self.processed_items,
            status="completed" if success else "failed",
            error=None if success else f"{len(self.errors)} items failed"
        )


class CrawlProgressTracker:
    """Helper class to track and emit crawl progress."""
    
    def __init__(self, project_id: int, crawl_id: str):
        self.project_id = project_id
        self.crawl_id = crawl_id
        self.pages_discovered = 0
        self.pages_crawled = 0
        self.errors = 0
    
    async def discover_page(self, url: str):
        """Register a newly discovered page."""
        self.pages_discovered += 1
        await self._emit_status("crawling", current_url=url)
    
    async def complete_page(self, url: str, success: bool = True):
        """Mark a page as crawled."""
        self.pages_crawled += 1
        if not success:
            self.errors += 1
        await self._emit_status("crawling", current_url=url)
    
    async def _emit_status(self, status: str, current_url: Optional[str] = None):
        """Emit current crawl status."""
        await SSEEventsService.emit_crawl_status(
            project_id=self.project_id,
            crawl_id=self.crawl_id,
            status=status,
            pages_discovered=self.pages_discovered,
            pages_crawled=self.pages_crawled,
            current_url=current_url,
            errors=self.errors
        )
    
    async def complete(self, success: bool = True):
        """Mark crawl as complete."""
        await self._emit_status("completed" if success else "failed")
