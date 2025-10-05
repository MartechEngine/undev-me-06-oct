# Orchestrator State Machine - Detailed Implementation

## Overview
This document provides the complete orchestrator state machine implementation. The system manages the full scan lifecycle with credit tracking, retries, and real-time progress updates.

### Server-Sent Events (SSE) and Privacy
- Event types include: `scan_started`, `scan_stage_changed`, `subtask_update`, `scan_completed`, `scan_failed`, `scan_timeout`.
- Payloads MUST NOT leak vendor names, raw request parameters, or secret tokens.
- Include `scan_id` and a correlation id header (e.g., `X-Correlation-Id`) to help trace logs end-to-end.
- Emit periodic heartbeats while scans are active to keep connections warm and detect client disconnects.
- Budget deltas can be emitted as summaries only (reserved/committed/saved), never raw pricing inputs.

### Dev SSE Echo for Validation
- In dev mode, expose a lightweight SSE echo endpoint to validate frontend consumption without running real scans.
- The endpoint streams a few synthetic events (e.g., every 1s) and then closes.
- Keep output schema identical to real scan events for drop-in UI testing.
- Example curl test:
  ```bash
  curl -N http://localhost:8000/api/v1/dev/sse/echo
  ```

### External Gateway Budget Envelopes
- Before provider calls, reserve credits using an estimated cost.
- On cache hit within TTL: commit 0 and record `saved` credits; emit `cache_hit` or `budget_updated` as appropriate.
- On success: commit actual billed cost (≤ estimate); reconcile delta and emit `budget_updated`.
- On error: refund reservation; retry/backoff per policy; escalate to DLQ on poison.
- Envelope fields include: `scan_id`, `project_id`, `provider`, `endpoint`, `params`, `params_hash`, `ttl_seconds`.

### Rate Limiting and Quotas
- Token-bucket rate limiters per provider; optional per-project/account buckets.
- Emit standard headers when applicable: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.
- Enforce per-project concurrency caps to avoid budget bursts.
- Surface `429` with `Retry-After` and consistent error payload.

### Retries and Dead-Letter Queue (DLQ)
- Apply provider-specific retry/backoff policies; cap attempts.
- Redact sensitive context in DLQ payloads; include correlation id.
- Provide a replay tool in staging; production replay gated by approvals.
- Emit SSE updates on retries and DLQ transitions where appropriate.

#### Standardized Error Response
- All scan operations follow the unified error response schema (see `09_UNIFIED_ERROR_HANDLING.md`)
- Trace IDs are propagated across all services for debugging
- Error classification follows the system-wide error categorization (see `09_UNIFIED_ERROR_HANDLING.md`)
- Retry logic with exponential backoff for transient failures (see `09_UNIFIED_ERROR_HANDLING.md`)
- Circuit breaker pattern for external service dependencies (see `09_UNIFIED_ERROR_HANDLING.md`)

For detailed implementation of error handling patterns, see the [Unified Error Handling](09_UNIFIED_ERROR_HANDLING.md) documentation.

### Metrics & Observability
- Prometheus counters/gauges (examples):
  - `external_calls_total{provider,endpoint,cache_hit}`
  - `external_bytes_total{provider,endpoint}`
  - `rate_limit_wait_seconds_total{provider}`
  - `quota_denied_total{provider}`
  - `provider_cost_credits_total{provider}`
- Structured logs include: `scan_id`, `params_hash`, `cache_age_s`, `cost_cents`, `correlation_id`.

For comprehensive monitoring and observability implementation, see the [Unified Monitoring and Observability](27_UNIFIED_MONITORING_AND_OBSERVABILITY.md) documentation.

### Provider Adapter Registry
- Central registry maps `provider` to adapter implementation (e.g., `razorpay`, `serp_vendor`, `psi`).
- Capability flags per adapter:
  - `supports_capture`, `supports_partial_refund`, `supports_batch`, `supports_delta`, `requires_signature`.
- Standard adapter methods (conceptual): `estimate()`, `execute()`, `capture()`, `refund()`, `verify_signature()`.
- Config-driven wiring with sane defaults; feature flags enable staged rollouts.
- Adapters must emit standardized events/logs and respect budget envelopes, rate limits, and error envelope.

## State Machine Architecture

### 1. Complete State Flow

```
queued → reserving_credits → running_subtasks → aggregating → ai_enrichment → scoring → completed
   ↓         ↓               ↓              ↓             ↓         ↓        ↓
failed ← canceled ← timeout ← timeout ← timeout ← timeout ← timeout ← timeout
```

### 2. State Definitions

```python
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

class ScanStatus(Enum):
    QUEUED = "queued"
    RESERVING_CREDITS = "reserving_credits"
    RUNNING_SUBTASKS = "running_subtasks"
    AGGREGATING = "aggregating"
    AI_ENRICHMENT = "ai_enrichment"
    SCORING = "scoring"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"
    TIMEOUT = "timeout"

@dataclass
class ScanState:
    scan_id: str
    current_stage: ScanStatus
    project_id: int
    user_id: int
    budget_credits: int
    reserved_credits: int = 0
    committed_credits: int = 0
    stage_progress: Dict[str, Any] = None
    subtasks_completed: int = 0
    subtasks_total: int = 0
    started_at: datetime = None
    updated_at: datetime = None
    error_message: str = None
    retry_count: int = 0
    
    def __post_init__(self):
        if self.stage_progress is None:
            self.stage_progress = {}
        if self.started_at is None:
            self.started_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()

class SubtaskType(Enum):
    CRAWL = "crawl"
    PSI = "pagespeed"
    GSC = "google_search_console"
    SERP = "search_results"
    BACKLINKS = "backlinks"
    ANALYZERS = "analyzers"
    AI_ENRICHMENT = "ai_enrichment"
    SCORING = "scoring"

@dataclass
class SubtaskDefinition:
    type: SubtaskType
    cost_credits: int
    timeout_seconds: int
    retry_limit: int = 3
    dependencies: List[SubtaskType] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []

# Standard subtask definitions
SUBTASK_CATALOG = {
    SubtaskType.CRAWL: SubtaskDefinition(
        type=SubtaskType.CRAWL,
        cost_credits=1,
        timeout_seconds=300,
        retry_limit=2
    ),
    SubtaskType.PSI: SubtaskDefinition(
        type=SubtaskType.PSI,
        cost_credits=3,
        timeout_seconds=120,
        retry_limit=2
    ),
    SubtaskType.GSC: SubtaskDefinition(
        type=SubtaskType.GSC,
        cost_credits=2,
        timeout_seconds=180,
        retry_limit=3
    ),
    SubtaskType.SERP: SubtaskDefinition(
        type=SubtaskType.SERP,
        cost_credits=5,
        timeout_seconds=150,
        retry_limit=2
    ),
    SubtaskType.BACKLINKS: SubtaskDefinition(
        type=SubtaskType.BACKLINKS,
        cost_credits=4,
        timeout_seconds=200,
        retry_limit=2
    ),
    SubtaskType.ANALYZERS: SubtaskDefinition(
        type=SubtaskType.ANALYZERS,
        cost_credits=8,
        timeout_seconds=600,
        retry_limit=1,
        dependencies=[SubtaskType.CRAWL, SubtaskType.PSI]
    ),
    SubtaskType.AI_ENRICHMENT: SubtaskDefinition(
        type=SubtaskType.AI_ENRICHMENT,
        cost_credits=15,
        timeout_seconds=300,
        retry_limit=1,
        dependencies=[SubtaskType.ANALYZERS]
    ),
    SubtaskType.SCORING: SubtaskDefinition(
        type=SubtaskType.SCORING,
        cost_credits=5,
        timeout_seconds=120,
        retry_limit=1,
        dependencies=[SubtaskType.AI_ENRICHMENT]
    )
}
```

### 3. Database Schema

```sql
-- Main scan orchestration table
CREATE TABLE scan_orchestrator (
    id BIGSERIAL PRIMARY KEY,
    scan_id UUID NOT NULL UNIQUE,
    project_id BIGINT NOT NULL REFERENCES projects(id),
    user_id BIGINT NOT NULL REFERENCES auth_user(id),
    current_stage VARCHAR(50) NOT NULL,
    budget_credits INTEGER NOT NULL,
    reserved_credits INTEGER DEFAULT 0,
    committed_credits INTEGER DEFAULT 0,
    stage_progress JSONB DEFAULT '{}',
    subtasks_completed INTEGER DEFAULT 0,
    subtasks_total INTEGER DEFAULT 0,
    started_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    
    INDEX idx_scan_project (project_id),
    INDEX idx_scan_user (user_id),
    INDEX idx_scan_stage (current_stage),
    INDEX idx_scan_updated (updated_at)
);

-- Individual subtask tracking
CREATE TABLE scan_subtasks (
    id BIGSERIAL PRIMARY KEY,
    scan_id UUID NOT NULL REFERENCES scan_orchestrator(scan_id),
    subtask_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) CHECK (status IN ('pending', 'running', 'completed', 'failed', 'skipped')),
    cost_credits INTEGER NOT NULL,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    result_data JSONB DEFAULT '{}',
    
    UNIQUE(scan_id, subtask_type),
    INDEX idx_subtask_scan (scan_id),
    INDEX idx_subtask_type (subtask_type),
    INDEX idx_subtask_status (status)
);

-- Stage transition history
CREATE TABLE scan_stage_history (
    id BIGSERIAL PRIMARY KEY,
    scan_id UUID NOT NULL REFERENCES scan_orchestrator(scan_id),
    from_stage VARCHAR(50),
    to_stage VARCHAR(50) NOT NULL,
    transition_reason TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_history_scan (scan_id),
    INDEX idx_history_created (created_at)
);
```

### 4. Orchestrator Service

```python
import asyncio
from typing import Dict, List, Optional
import logging
from datetime import datetime, timedelta

class ScanOrchestrator:
    """Main orchestrator service managing scan lifecycle"""
    
    def __init__(self, db, credit_system, data_bank, sse_manager):
        self.db = db
        self.credit_system = credit_system
        self.data_bank = data_bank
        self.sse = sse_manager
        self.logger = logging.getLogger(__name__)
    
    async def start_scan(
        self, 
        project_id: int, 
        user_id: int, 
        scan_config: Dict[str, Any]
    ) -> str:
        """Start a new scan with proper orchestration"""
        
        scan_id = str(uuid.uuid4())
        
        # Calculate required subtasks and credits
        required_subtasks = self._determine_required_subtasks(scan_config)
        total_cost = sum(SUBTASK_CATALOG[st].cost_credits for st in required_subtasks)
        
        # Reserve credits
        try:
            reservation = await self.credit_system.reserve_credits(
                user_id=user_id,
                reservation_key=f"scan:{scan_id}",
                amount=total_cost,
                expires_in_minutes=120
            )
        except InsufficientCreditsError as e:
            await self._emit_error(scan_id, str(e))
            raise
        
        # Create scan record
        scan_state = ScanState(
            scan_id=scan_id,
            current_stage=ScanStatus.QUEUED,
            project_id=project_id,
            user_id=user_id,
            budget_credits=total_cost,
            reserved_credits=total_cost,
            subtasks_total=len(required_subtasks)
        )
        
        await self.db.execute("""
            INSERT INTO scan_orchestrator (
                scan_id, project_id, user_id, current_stage, 
                budget_credits, reserved_credits, subtasks_total
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, [
            scan_id, project_id, user_id, ScanStatus.QUEUED.value,
            total_cost, total_cost, len(required_subtasks)
        ])
        
        # Emit initial event
        await self._emit_stage_change(scan_state)
        
        # Start orchestration
        asyncio.create_task(self._run_orchestration(scan_id))
        
        return scan_id
    
    async def _run_orchestration(self, scan_id: str):
        """Main orchestration loop"""
        
        scan_state = await self._get_scan_state(scan_id)
        
        try:
            # Stage 1: Reserving Credits (already done)
            await self._transition_stage(scan_state, ScanStatus.RESERVING_CREDITS)
            
            # Stage 2: Running Subtasks
            await self._transition_stage(scan_state, ScanStatus.RUNNING_SUBTASKS)
            await self._execute_subtasks(scan_state)
            
            # Stage 3: Aggregating Results
            await self._transition_stage(scan_state, ScanStatus.AGGREGATING)
            await self._aggregate_results(scan_state)
            
            # Stage 4: AI Enrichment
            await self._transition_stage(scan_state, ScanStatus.AI_ENRICHMENT)
            await self._run_ai_enrichment(scan_state)
            
            # Stage 5: Final Scoring
            await self._transition_stage(scan_state, ScanStatus.SCORING)
            await self._calculate_final_scores(scan_state)
            
            # Stage 6: Complete
            await self._complete_scan(scan_state)
            
        except Exception as e:
            await self._fail_scan(scan_state, str(e))
    
    async def _execute_subtasks(self, scan_state: ScanState):
        """Execute all required subtasks with dependency management"""
        
        required_subtasks = self._get_required_subtasks(scan_state.scan_id)
        
        # Create subtask records
        for subtask_type in required_subtasks:
            subtask_def = SUBTASK_CATALOG[subtask_type]
            await self.db.execute("""
                INSERT INTO scan_subtasks (scan_id, subtask_type, status, cost_credits)
                VALUES ($1, $2, $3, $4)
            """, [
                scan_state.scan_id,
                subtask_type.value,
                "pending",
                subtask_def.cost_credits
            ])
        
        # Execute subtasks respecting dependencies
        completed_subtasks = set()
        
        while len(completed_subtasks) < len(required_subtasks):
            ready_subtasks = [
                st for st in required_subtasks
                if st not in completed_subtasks and
                all(dep in completed_subtasks for dep in SUBTASK_CATALOG[st].dependencies)
            ]
            
            if not ready_subtasks:
                break
            
            # Execute ready subtasks in parallel
            tasks = [
                self._execute_single_subtask(scan_state, subtask_type)
                for subtask_type in ready_subtasks
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for subtask_type, result in zip(ready_subtasks, results):
                if isinstance(result, Exception):
                    await self._handle_subtask_failure(scan_state, subtask_type, str(result))
                    completed_subtasks.add(subtask_type)
                else:
                    completed_subtasks.add(subtask_type)
                    await self._update_subtask_progress(scan_state)
    
    async def _execute_single_subtask(
        self, 
        scan_state: ScanState, 
        subtask_type: SubtaskType
    ) -> Dict[str, Any]:
        """Execute a single subtask with retries"""
        
        subtask_def = SUBTASK_CATALOG[subtask_type]
        
        # Update subtask status
        await self.db.execute("""
            UPDATE scan_subtasks 
            SET status = 'running', started_at = CURRENT_TIMESTAMP
            WHERE scan_id = $1 AND subtask_type = $2
        """, [scan_state.scan_id, subtask_type.value])
        
        # Execute with retries
        last_error = None
        for attempt in range(subtask_def.retry_limit + 1):
            try:
                result = await asyncio.wait_for(
                    self._run_subtask_logic(scan_state, subtask_type),
                    timeout=subtask_def.timeout_seconds
                )
                
                # Update subtask as completed
                await self.db.execute("""
                    UPDATE scan_subtasks 
                    SET status = 'completed', completed_at = CURRENT_TIMESTAMP, result_data = $3
                    WHERE scan_id = $1 AND subtask_type = $2
                """, [scan_state.scan_id, subtask_type.value, json.dumps(result)])
                
                return result
                
            except asyncio.TimeoutError:
                last_error = f"Timeout after {subtask_def.timeout_seconds}s"
            except Exception as e:
                last_error = str(e)
            
            if attempt < subtask_def.retry_limit:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        raise Exception(f"Subtask {subtask_type.value} failed: {last_error}")
    
    async def _run_subtask_logic(
        self, 
        scan_state: ScanState, 
        subtask_type: SubtaskType
    ) -> Dict[str, Any]:
        """Actual subtask execution logic"""
        
        if subtask_type == SubtaskType.CRAWL:
            return await self._crawl_website(scan_state)
        elif subtask_type == SubtaskType.PSI:
            return await self._run_pagespeed_insights(scan_state)
        elif subtask_type == SubtaskType.GSC:
            return await self._fetch_gsc_data(scan_state)
        elif subtask_type == SubtaskType.SERP:
            return await self._fetch_serp_data(scan_state)
        elif subtask_type == SubtaskType.BACKLINKS:
            return await self._fetch_backlinks(scan_state)
        elif subtask_type == SubtaskType.ANALYZERS:
            return await self._run_analyzers(scan_state)
        elif subtask_type == SubtaskType.AI_ENRICHMENT:
            return await self._run_ai_enrichment(scan_state)
        elif subtask_type == SubtaskType.SCORING:
            return await self._calculate_scores(scan_state)
        
        raise ValueError(f"Unknown subtask type: {subtask_type}")
    
    async def _transition_stage(self, scan_state: ScanState, new_stage: ScanStatus):
        """Transition to new stage with proper tracking"""
        
        old_stage = scan_state.current_stage
        scan_state.current_stage = new_stage
        scan_state.updated_at = datetime.utcnow()
        
        # Update database
        await self.db.execute("""
            UPDATE scan_orchestrator 
            SET current_stage = $1, updated_at = $2
            WHERE scan_id = $3
        """, [new_stage.value, scan_state.updated_at, scan_state.scan_id])
        
        # Record stage history
        await self.db.execute("""
            INSERT INTO scan_stage_history (scan_id, from_stage, to_stage)
            VALUES ($1, $2, $3)
        """, [scan_state.scan_id, old_stage.value, new_stage.value])
        
        # Emit SSE event
        await self._emit_stage_change(scan_state)
    
    async def _complete_scan(self, scan_state: ScanState):
        """Complete scan and finalize credits"""
        
        # Calculate actual credits used
        actual_cost = scan_state.committed_credits
        
        # Commit reservation
        reservation = await self.credit_system.commit_credits(
            f"scan:{scan_state.scan_id}",
            actual_cost
        )
        
        # Update scan as completed
        await self.db.execute("""
            UPDATE scan_orchestrator 
            SET current_stage = $1, completed_at = $2, committed_credits = $3
            WHERE scan_id = $4
        """, [ScanStatus.COMPLETED.value, datetime.utcnow(), actual_cost, scan_state.scan_id])
        
        # Final SSE event
        await self.sse.emit_event(scan_state.user_id, {
            "event": "scan_completed",
            "scan_id": scan_state.scan_id,
            "credits_used": actual_cost,
            "credits_saved": scan_state.budget_credits - actual_cost
        })
    
    async def _fail_scan(self, scan_state: ScanState, error_message: str):
        """Fail scan and refund credits"""
        
        # Refund unused credits
        await self.credit_system.refund_credits(f"scan:{scan_state.scan_id}")
        
        # Update scan as failed
        await self.db.execute("""
            UPDATE scan_orchestrator 
            SET current_stage = $1, error_message = $2, completed_at = $3
            WHERE scan_id = $4
        """, [ScanStatus.FAILED.value, error_message, datetime.utcnow(), scan_state.scan_id])
        
        # Emit error event
        await self.sse.emit_event(scan_state.user_id, {
            "event": "scan_failed",
            "scan_id": scan_state.scan_id,
            "error": error_message
        })
    
    async def _emit_stage_change(self, scan_state: ScanState):
        """Emit SSE event for stage change"""
        
        progress = {
            "completed": scan_state.subtasks_completed,
            "total": scan_state.subtasks_total,
            "stage": scan_state.current_stage.value
        }
        
        await self.sse.emit_event(scan_state.user_id, {
            "event": "scan_stage_changed",
            "scan_id": scan_state.scan_id,
            "stage": scan_state.current_stage.value,
            "progress": progress,
            "credits": {
                "reserved": scan_state.reserved_credits,
                "committed": scan_state.committed_credits
            }
        })
    
    async def _update_subtask_progress(self, scan_state: ScanState):
        """Update progress after subtask completion"""
        
        result = await self.db.fetch_one("""
            SELECT COUNT(*) as completed
            FROM scan_subtasks
            WHERE scan_id = $1 AND status = 'completed'
        """, [scan_state.scan_id])
        
        scan_state.subtasks_completed = result["completed"]
        
        await self.db.execute("""
            UPDATE scan_orchestrator 
            SET subtasks_completed = $1, updated_at = $2
            WHERE scan_id = $3
        """, [scan_state.subtasks_completed, datetime.utcnow(), scan_state.scan_id])
        
        await self._emit_stage_change(scan_state)
```

### 5. Timeout and Retry Management

```python
class TimeoutManager:
    """Manages timeouts for orchestrator stages"""
    
    STAGE_TIMEOUTS = {
        ScanStatus.RESERVING_CREDITS: 30,      # 30 seconds
        ScanStatus.RUNNING_SUBTASKS: 1800,    # 30 minutes
        ScanStatus.AGGREGATING: 300,          # 5 minutes
        ScanStatus.AI_ENRICHMENT: 600,        # 10 minutes
        ScanStatus.SCORING: 300,              # 5 minutes
    }
    
    async def check_timeouts(self):
        """Check for timed-out scans and handle appropriately"""
        
        timeout_scans = await self.db.fetch_all("""
            SELECT scan_id, current_stage, started_at, updated_at
            FROM scan_orchestrator
            WHERE current_stage NOT IN ('completed', 'failed', 'canceled', 'timeout')
            AND updated_at < CURRENT_TIMESTAMP - INTERVAL '1 hour'
        """)
        
        for scan in timeout_scans:
            stage_timeout = self.STAGE_TIMEOUTS.get(scan["current_stage"], 3600)
            
            # Check if specific stage has timed out
            if scan["updated_at"] < datetime.utcnow() - timedelta(seconds=stage_timeout):
                await self._handle_timeout(scan["scan_id"], scan["current_stage"])
    
    async def _handle_timeout(self, scan_id: str, stage: str):
        """Handle stage timeout"""
        
        await self.db.execute("""
            UPDATE scan_orchestrator 
            SET current_stage = 'timeout', error_message = $1
            WHERE scan_id = $2
        """, [f"Timeout in stage: {stage}", scan_id])
        
        # Emit timeout event
        scan_state = await self._get_scan_state(scan_id)
        await self.sse.emit_event(scan_state.user_id, {
            "event": "scan_timeout",
            "scan_id": scan_id,
            "stage": stage
        })
```

### 6. API Endpoints

```python
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

router = APIRouter(prefix="/api/v1/scans", tags=["scans"])

@router.post("/")
async def create_scan(
    scan_request: ScanRequest,
    current_user: User = Depends(get_current_user),
    orchestrator: ScanOrchestrator = Depends(get_orchestrator)
):
    """Create and start a new scan"""
    
    scan_id = await orchestrator.start_scan(
        project_id=scan_request.project_id,
        user_id=current_user.id,
        scan_config=scan_request.config
    )
    
    return {"scan_id": scan_id, "status": "queued"}

@router.get("/{scan_id}")
async def get_scan_status(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed scan status"""
    
    scan = await db.fetch_one("""
        SELECT * FROM scan_orchestrator WHERE scan_id = $1 AND user_id = $2
    """, [scan_id, current_user.id])
    
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    subtasks = await db.fetch_all("""
        SELECT * FROM scan_subtasks WHERE scan_id = $1 ORDER BY subtask_type
    """, [scan_id])
    
    return {
        "scan": dict(scan),
        "subtasks": [dict(st) for st in subtasks]
    }

@router.post("/{scan_id}/cancel")
async def cancel_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    orchestrator: ScanOrchestrator = Depends(get_orchestrator)
):
    """Cancel an ongoing scan"""
    
    await orchestrator.cancel_scan(scan_id, current_user.id)
    return {"status": "canceled"}

@router.get("/{scan_id}/events")
async def scan_events(
    scan_id: str,
    current_user: User = Depends(get_current_user)
):
    """SSE endpoint for real-time scan events"""
    
    return EventSourceResponse(
        scan_sse_generator(scan_id, current_user.id)
    )
```

### 7. Monitoring and Health Checks

```python
class OrchestratorHealth:
    """Monitor orchestrator health and performance"""
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get comprehensive system health"""
        
        # Active scans
        active_scans = await self.db.fetch_one("""
            SELECT COUNT(*) as count,
                   AVG(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - started_at))) as avg_duration
            FROM scan_orchestrator
            WHERE current_stage NOT IN ('completed', 'failed', 'canceled', 'timeout')
        """)
        
        # Queue depth
        queued_scans = await self.db.fetch_one("""
            SELECT COUNT(*) as count FROM scan_orchestrator
            WHERE current_stage = 'queued'
        """)
        
        # Error rate (last hour)
        error_rate = await self.db.fetch_one("""
            SELECT 
                COUNT(*) FILTER (WHERE current_stage IN ('failed', 'timeout')) * 100.0 / 
                GREATEST(COUNT(*), 1) as rate
            FROM scan_orchestrator
            WHERE started_at > CURRENT_TIMESTAMP - INTERVAL '1 hour'
        """)
        
        return {
            "active_scans": active_scans["count"],
            "avg_scan_duration": active_scans["avg_duration"],
            "queued_scans": queued_scans["count"],
            "error_rate": float(error_rate["rate"]),
            "system_status": "healthy" if active_scans["count"] < 100 else "overloaded"
        }
```

This orchestrator implementation provides a robust, scalable system for managing complex scan workflows with proper credit tracking, error handling, and real-time progress updates.
