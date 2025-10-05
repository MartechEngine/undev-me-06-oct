"""
External API Job Processing with Single-Flight Pattern
Prevents duplicate API calls, implements worker ownership, TTL-based caching,
and global/project data reuse as per improved architecture.
"""
from typing import Dict, Any, Optional, Callable, Set
from enum import Enum
from datetime import datetime, timedelta
import asyncio
import uuid
import hashlib
import json
from dataclasses import dataclass, asdict

from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)


class JobState(str, Enum):
    """External API job processing states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class JobScope(str, Enum):
    """Job data scope for reuse optimization."""
    GLOBAL = "global"          # Reusable across all projects/users
    PROJECT = "project"        # Reusable within project
    USER = "user"             # User-specific data
    SCAN = "scan"             # Scan-specific data


@dataclass
class JobRequest:
    """Represents an external API job request."""
    job_type: str
    parameters: Dict[str, Any]
    scope: JobScope
    project_id: Optional[int] = None
    user_id: Optional[int] = None
    scan_id: Optional[str] = None
    priority: int = 5  # 1=highest, 10=lowest
    timeout_seconds: int = 300
    max_retries: int = 3
    cache_ttl_seconds: int = 3600
    
    def generate_cache_key(self) -> str:
        """Generate cache key based on job type, parameters, and scope."""
        # Create deterministic hash from job parameters
        param_str = json.dumps(self.parameters, sort_keys=True)
        param_hash = hashlib.sha256(param_str.encode()).hexdigest()[:16]
        
        # Include scope-specific identifiers
        scope_key = ""
        if self.scope == JobScope.GLOBAL:
            scope_key = "global"
        elif self.scope == JobScope.PROJECT and self.project_id:
            scope_key = f"project_{self.project_id}"
        elif self.scope == JobScope.USER and self.user_id:
            scope_key = f"user_{self.user_id}"
        elif self.scope == JobScope.SCAN and self.scan_id:
            scope_key = f"scan_{self.scan_id}"
        
        return f"{self.job_type}:{scope_key}:{param_hash}"


@dataclass
class JobExecution:
    """Represents a job execution context."""
    job_id: str
    request: JobRequest
    state: JobState
    cache_key: str
    worker_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    credits_consumed: int = 0
    
    def __post_init__(self):
        if not hasattr(self, 'job_id') or not self.job_id:
            self.job_id = str(uuid.uuid4())


class ExternalAPIJobProcessor:
    """
    Single-flight external API job processor with caching, worker ownership,
    and scope-based data reuse optimization.
    """
    
    def __init__(self):
        self.job_handlers: Dict[str, Callable] = {}
        self.active_jobs: Dict[str, JobExecution] = {}  # job_id -> execution
        self.cache_locks: Dict[str, asyncio.Lock] = {}  # cache_key -> lock
        self.job_cache: Dict[str, Dict[str, Any]] = {}  # cache_key -> cached result
        self.cache_timestamps: Dict[str, datetime] = {}  # cache_key -> timestamp
        self.worker_id = str(uuid.uuid4())
        
        # Configuration
        self.max_concurrent_jobs = getattr(settings, 'API_JOB_MAX_CONCURRENT', 10)
        self.cache_cleanup_interval = getattr(settings, 'API_JOB_CACHE_CLEANUP_SECONDS', 300)
        
        # Start cache cleanup task only if an event loop is running (e.g., app context)
        try:
            asyncio.get_running_loop()
            asyncio.create_task(self._cache_cleanup_loop())
        except RuntimeError:
            # No running loop (e.g., offline scripts). Skip scheduling; not needed.
            pass
    
    def register_job_handler(self, job_type: str, handler: Callable):
        """Register a handler for a specific job type."""
        self.job_handlers[job_type] = handler
        logger.info(f"Registered job handler: {job_type}")
    
    async def submit_job(self, request: JobRequest) -> str:
        """Submit a job for processing with single-flight optimization."""
        cache_key = request.generate_cache_key()
        
        # Check if result is already cached and valid
        cached_result = await self._get_cached_result(cache_key, request.cache_ttl_seconds)
        if cached_result:
            # Create a virtual job execution for the cached result
            job_id = str(uuid.uuid4())
            execution = JobExecution(
                job_id=job_id,
                request=request,
                state=JobState.CACHED,
                cache_key=cache_key,
                result_data=cached_result,
                completed_at=datetime.utcnow()
            )
            
            # Publish cache hit event
            if request.project_id:
                await sse_manager.publish_event(
                    project_id=request.project_id,
                    event_type=SSEEventType.CACHE_HIT,
                    data={
                        "job_id": job_id,
                        "job_type": request.job_type,
                        "cache_key": cache_key,
                        "scope": request.scope
                    },
                    privacy_level=PrivacyLevel.INTERNAL
                )
            
            return job_id
        
        # Check if job is already running (single-flight)
        running_job = await self._find_running_job(cache_key)
        if running_job:
            logger.info(f"Job already running for cache key {cache_key}, returning existing job_id: {running_job.job_id}")
            return running_job.job_id
        
        # Create new job execution
        job_id = str(uuid.uuid4())
        execution = JobExecution(
            job_id=job_id,
            request=request,
            state=JobState.PENDING,
            cache_key=cache_key
        )
        
        self.active_jobs[job_id] = execution
        
        # Start processing asynchronously
        asyncio.create_task(self._process_job(execution))
        
        return job_id
    
    async def _find_running_job(self, cache_key: str) -> Optional[JobExecution]:
        """Find if there's already a running job for the same cache key."""
        for execution in self.active_jobs.values():
            if execution.cache_key == cache_key and execution.state == JobState.RUNNING:
                return execution
        return None
    
    async def _get_cached_result(self, cache_key: str, ttl_seconds: int) -> Optional[Dict[str, Any]]:
        """Get cached result if valid and not expired."""
        if cache_key not in self.job_cache:
            return None
        
        cache_time = self.cache_timestamps.get(cache_key)
        if not cache_time:
            return None
        
        # Check if cache is expired
        if datetime.utcnow() - cache_time > timedelta(seconds=ttl_seconds):
            # Remove expired cache
            self.job_cache.pop(cache_key, None)
            self.cache_timestamps.pop(cache_key, None)
            return None
        
        return self.job_cache[cache_key]
    
    async def _process_job(self, execution: JobExecution):
        """Process a job through its lifecycle."""
        try:
            # Acquire cache lock to prevent duplicate processing
            if execution.cache_key not in self.cache_locks:
                self.cache_locks[execution.cache_key] = asyncio.Lock()
            
            async with self.cache_locks[execution.cache_key]:
                # Double-check cache after acquiring lock
                cached_result = await self._get_cached_result(
                    execution.cache_key, 
                    execution.request.cache_ttl_seconds
                )
                if cached_result:
                    execution.state = JobState.CACHED
                    execution.result_data = cached_result
                    execution.completed_at = datetime.utcnow()
                    return
                
                # Transition to running state
                execution.state = JobState.RUNNING
                execution.worker_id = self.worker_id
                execution.started_at = datetime.utcnow()
                
                # Publish job started event
                if execution.request.project_id:
                    await sse_manager.publish_event(
                        project_id=execution.request.project_id,
                        event_type=SSEEventType.JOB_STARTED,
                        data={
                            "job_id": execution.job_id,
                            "job_type": execution.request.job_type,
                            "worker_id": execution.worker_id,
                            "scope": execution.request.scope
                        },
                        privacy_level=PrivacyLevel.INTERNAL
                    )
                
                # Execute the job
                await self._execute_job(execution)
                
                # Cache the result
                if execution.state == JobState.COMPLETED and execution.result_data:
                    self.job_cache[execution.cache_key] = execution.result_data
                    self.cache_timestamps[execution.cache_key] = datetime.utcnow()
        
        except Exception as e:
            logger.error(f"Job {execution.job_id} processing failed: {str(e)}")
            execution.state = JobState.FAILED
            execution.error_message = str(e)
            execution.completed_at = datetime.utcnow()
        
        finally:
            # Cleanup
            self.active_jobs.pop(execution.job_id, None)
    
    async def _execute_job(self, execution: JobExecution):
        """Execute the actual job with retries."""
        request = execution.request
        
        for attempt in range(request.max_retries + 1):
            try:
                # Get handler for job type
                handler = self.job_handlers.get(request.job_type)
                if not handler:
                    raise ValueError(f"No handler registered for job type: {request.job_type}")
                
                # Execute with timeout
                result = await asyncio.wait_for(
                    handler(request),
                    timeout=request.timeout_seconds
                )
                
                execution.state = JobState.COMPLETED
                execution.result_data = result
                execution.completed_at = datetime.utcnow()
                
                # Publish job completed event
                if request.project_id:
                    await sse_manager.publish_event(
                        project_id=request.project_id,
                        event_type=SSEEventType.JOB_COMPLETED,
                        data={
                            "job_id": execution.job_id,
                            "job_type": request.job_type,
                            "credits_consumed": execution.credits_consumed,
                            "duration_seconds": (execution.completed_at - execution.started_at).total_seconds(),
                            "attempt": attempt + 1
                        },
                        privacy_level=PrivacyLevel.INTERNAL
                    )
                
                logger.info(f"Job {execution.job_id} completed successfully on attempt {attempt + 1}")
                return
                
            except asyncio.TimeoutError:
                execution.retry_count = attempt + 1
                error_msg = f"Job timeout on attempt {attempt + 1}"
                logger.warning(f"Job {execution.job_id}: {error_msg}")
                
                if attempt < request.max_retries:
                    # Exponential backoff
                    delay = min(2 ** attempt, 60)
                    await asyncio.sleep(delay)
                else:
                    execution.state = JobState.FAILED
                    execution.error_message = error_msg
                    execution.completed_at = datetime.utcnow()
                    
            except Exception as e:
                execution.retry_count = attempt + 1
                error_msg = f"Job error on attempt {attempt + 1}: {str(e)}"
                logger.error(f"Job {execution.job_id}: {error_msg}")
                
                if attempt < request.max_retries:
                    # Exponential backoff
                    delay = min(2 ** attempt, 60)
                    await asyncio.sleep(delay)
                else:
                    execution.state = JobState.FAILED
                    execution.error_message = str(e)
                    execution.completed_at = datetime.utcnow()
                    
                    # Publish job failed event
                    if request.project_id:
                        await sse_manager.publish_event(
                            project_id=request.project_id,
                            event_type=SSEEventType.JOB_FAILED,
                            data={
                                "job_id": execution.job_id,
                                "job_type": request.job_type,
                                "error": str(e),
                                "attempts": attempt + 1
                            },
                            privacy_level=PrivacyLevel.INTERNAL
                        )
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current job status."""
        execution = self.active_jobs.get(job_id)
        if not execution:
            return None
        
        status = {
            "job_id": job_id,
            "job_type": execution.request.job_type,
            "state": execution.state,
            "cache_key": execution.cache_key,
            "worker_id": execution.worker_id,
            "retry_count": execution.retry_count,
            "credits_consumed": execution.credits_consumed
        }
        
        if execution.started_at:
            status["started_at"] = execution.started_at.isoformat()
        
        if execution.completed_at:
            status["completed_at"] = execution.completed_at.isoformat()
            status["duration_seconds"] = (execution.completed_at - execution.started_at).total_seconds()
        
        if execution.error_message:
            status["error"] = execution.error_message
        
        return status
    
    async def _cache_cleanup_loop(self):
        """Periodic cleanup of expired cache entries."""
        while True:
            try:
                await asyncio.sleep(self.cache_cleanup_interval)
                
                current_time = datetime.utcnow()
                expired_keys = []
                
                for cache_key, timestamp in self.cache_timestamps.items():
                    # Use a conservative TTL for cleanup (24 hours)
                    if current_time - timestamp > timedelta(hours=24):
                        expired_keys.append(cache_key)
                
                for key in expired_keys:
                    self.job_cache.pop(key, None)
                    self.cache_timestamps.pop(key, None)
                    self.cache_locks.pop(key, None)
                
                if expired_keys:
                    logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
                    
            except Exception as e:
                logger.error(f"Cache cleanup error: {str(e)}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            "cached_entries": len(self.job_cache),
            "active_jobs": len(self.active_jobs),
            "cache_locks": len(self.cache_locks),
            "worker_id": self.worker_id
        }


# Global job processor instance
job_processor = ExternalAPIJobProcessor()




