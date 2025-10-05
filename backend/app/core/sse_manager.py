"""
Enhanced SSE Manager

Comprehensive SSE event management with privacy redaction, heartbeat mechanism,
correlation IDs, and fallback handling for real-time communication.
"""
from typing import Dict, Any, List, Optional, AsyncGenerator
from fastapi import Request
import asyncio
import json
import uuid
import time
from datetime import datetime, timedelta
from enum import Enum
import re

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class SSEEventType(str, Enum):
    """Comprehensive SSE event types with privacy considerations."""
    # Scan Events
    SCAN_STARTED = "SCAN_STARTED"
    SCAN_COMPLETED = "SCAN_COMPLETED"
    SCAN_FAILED = "SCAN_FAILED"
    SCAN_CANCELED = "SCAN_CANCELED"
    STAGE_CHANGED = "STAGE_CHANGED"
    SUBTASK_STARTED = "SUBTASK_STARTED"
    SUBTASK_COMPLETED = "SUBTASK_COMPLETED"
    SUBTASK_FAILED = "SUBTASK_FAILED"
    
    # Progress Events
    PROGRESS_UPDATE = "PROGRESS_UPDATE"
    BATCH_PROGRESS = "BATCH_PROGRESS"
    # Job Lifecycle (used by job_processor)
    JOB_STARTED = "JOB_STARTED"
    JOB_COMPLETED = "JOB_COMPLETED"
    JOB_FAILED = "JOB_FAILED"
    
    # Cache Events
    CACHE_HIT = "CACHE_HIT"
    CACHE_MISS = "CACHE_MISS"
    CACHE_INVALIDATED = "CACHE_INVALIDATED"
    
    # Budget and Credit Events
    BUDGET_UPDATED = "BUDGET_UPDATED"
    CREDIT_CONSUMED = "CREDIT_CONSUMED"
    CREDIT_RESERVED = "CREDIT_RESERVED"
    CREDIT_REFUNDED = "CREDIT_REFUNDED"
    BUDGET_WARNING = "BUDGET_WARNING"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    
    # Content Events
    CONTENT_GENERATED = "CONTENT_GENERATED"
    CONTENT_ANALYZED = "CONTENT_ANALYZED"
    ASSET_UPLOADED = "ASSET_UPLOADED"
    ASSET_PROCESSED = "ASSET_PROCESSED"
    
    # AI Events
    AI_RESPONSE_READY = "AI_RESPONSE_READY"
    AI_PROCESSING = "AI_PROCESSING"
    AI_ERROR = "AI_ERROR"
    
    # System Events
    HEARTBEAT = "HEARTBEAT"
    CONNECTION_ESTABLISHED = "CONNECTION_ESTABLISHED"
    RECONNECTION_SUCCESS = "RECONNECTION_SUCCESS"
    ERROR = "ERROR"
    WARNING = "WARNING"
    
    # Notification Events
    NOTIFICATION_NEW = "NOTIFICATION_NEW"
    NOTIFICATION_READ = "NOTIFICATION_READ"
    
    # Collaboration Events
    USER_JOINED = "USER_JOINED"
    USER_LEFT = "USER_LEFT"
    DOCUMENT_LOCKED = "DOCUMENT_LOCKED"
    DOCUMENT_UNLOCKED = "DOCUMENT_UNLOCKED"


class PrivacyLevel(str, Enum):
    """Privacy levels for event data redaction."""
    PUBLIC = "public"          # No redaction needed
    INTERNAL = "internal"      # Redact vendor/external details
    SENSITIVE = "sensitive"    # Redact all identifying information
    CONFIDENTIAL = "confidential"  # Minimal data only


class SSEConnection:
    """Represents an active SSE connection."""
    
    def __init__(
        self,
        connection_id: str,
        user_id: int,
        project_id: int,
        request: Request,
        filters: Optional[Dict[str, Any]] = None
    ):
        self.connection_id = connection_id
        self.user_id = user_id
        self.project_id = project_id
        self.request = request
        self.filters = filters or {}
        self.created_at = datetime.utcnow()
        self.last_heartbeat = datetime.utcnow()
        self.last_event_id = None
        self.event_count = 0
        self.is_active = True
        self.queue = asyncio.Queue(maxsize=100)
        
    def should_receive_event(self, event_type: str, project_id: int, event_data: Dict[str, Any]) -> bool:
        """Check if connection should receive this event."""
        # Project filter
        if self.project_id != project_id:
            return False
        
        # Scan ID filter
        if self.filters.get("scan_id") and event_data.get("scan_id") != self.filters["scan_id"]:
            return False
        
        # Event type filter
        if self.filters.get("event_types") and event_type not in self.filters["event_types"]:
            return False
        
        return True
    
    async def send_event(self, event: Dict[str, Any]):
        """Send event to connection queue."""
        if not self.is_active:
            return
        
        try:
            await self.queue.put(event)
            self.event_count += 1
        except asyncio.QueueFull:
            logger.warning(f"Event queue full for connection {self.connection_id}")
    
    def disconnect(self):
        """Mark connection as disconnected."""
        self.is_active = False


class SSEManager:
    """Enhanced SSE Manager with privacy redaction and comprehensive event handling."""
    
    def __init__(self):
        self.connections: Dict[str, SSEConnection] = {}
        self.heartbeat_interval = 30  # seconds
        self.connection_timeout = 300  # 5 minutes
        self._heartbeat_task = None
        self._cleanup_task = None
        # Track server start for uptime stats
        self.started_at = datetime.utcnow()
        
    async def start(self):
        """Start background tasks."""
        if not self._heartbeat_task:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def stop(self):
        """Stop background tasks."""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
    
    async def create_connection(
        self,
        user_id: int,
        project_id: int,
        request: Request,
        filters: Optional[Dict[str, Any]] = None,
        last_event_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """Create a new SSE connection and yield events."""
        connection_id = str(uuid.uuid4())
        connection = SSEConnection(connection_id, user_id, project_id, request, filters)
        
        self.connections[connection_id] = connection
        
        try:
            # Send connection established event
            await self._send_connection_event(connection, last_event_id)
            
            # Start event streaming
            async for event_data in self._stream_events(connection):
                yield event_data
                
        except asyncio.CancelledError:
            logger.info(f"SSE connection cancelled: {connection_id}")
        except Exception as e:
            logger.error(f"SSE connection error: {str(e)}")
        finally:
            connection.disconnect()
            self.connections.pop(connection_id, None)
            logger.info(f"SSE connection closed: {connection_id}")
    
    async def publish_event(
        self,
        project_id: int,
        event_type: SSEEventType,
        data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        privacy_level: PrivacyLevel = PrivacyLevel.INTERNAL,
        target_user_ids: Optional[List[int]] = None
    ):
        """Publish event to all relevant connections."""
        event_id = str(uuid.uuid4())
        correlation_id = correlation_id or str(uuid.uuid4())
        
        # Apply privacy redaction
        redacted_data = self._apply_privacy_redaction(data, privacy_level)
        
        event = {
            "id": event_id,
            "event": event_type.value if isinstance(event_type, Enum) else str(event_type),
            "data": json.dumps({
                "event_id": event_id,
                "correlation_id": correlation_id,
                "event_type": event_type.value if isinstance(event_type, Enum) else str(event_type),
                "project_id": project_id,
                "timestamp": datetime.utcnow().isoformat(),
                "data": redacted_data
            }),
            "retry": 3000
        }
        
        # Send to relevant connections
        for connection in self.connections.values():
            if connection.should_receive_event(event_type, project_id, redacted_data):
                # Additional user filtering
                if target_user_ids and connection.user_id not in target_user_ids:
                    continue
                
                await connection.send_event(event)
        
        logger.debug(f"Published SSE event: {event_type} for project {project_id}")

    async def publish_event_to_user(
        self,
        user_id: int,
        event_type: SSEEventType,
        data: Dict[str, Any],
        correlation_id: Optional[str] = None,
        privacy_level: PrivacyLevel = PrivacyLevel.INTERNAL,
    ):
        """Publish an event to all active connections for a specific user across projects.

        This is useful for user‑scoped events (e.g., credit balance updates) that are not tied to a
        single project page. The payload will include the receiving connection's project_id.
        """
        event_id = str(uuid.uuid4())
        correlation_id = correlation_id or str(uuid.uuid4())

        for connection in list(self.connections.values()):
            if not connection.is_active or connection.user_id != user_id:
                continue

            # Apply privacy redaction per event
            redacted_data = self._apply_privacy_redaction(data, privacy_level)

            event = {
                "id": str(uuid.uuid4()),
                "event": event_type.value if isinstance(event_type, Enum) else str(event_type),
                "data": json.dumps({
                    "event_id": event_id,
                    "correlation_id": correlation_id,
                    "event_type": event_type.value if isinstance(event_type, Enum) else str(event_type),
                    "project_id": connection.project_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "data": redacted_data,
                }),
                "retry": 3000,
            }

            await connection.send_event(event)

        logger.debug(f"Published SSE user event: {event_type} for user {user_id}")
    
    async def _stream_events(self, connection: SSEConnection) -> AsyncGenerator[str, None]:
        """Stream events for a specific connection."""
        while connection.is_active:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(connection.queue.get(), timeout=1.0)
                connection.last_event_id = event.get("id")
                
                # Format SSE event
                sse_data = self._format_sse_event(event)
                yield sse_data
                
            except asyncio.TimeoutError:
                # Heartbeats are handled exclusively by the background heartbeat loop
                # to avoid duplicate emissions.
                pass
                
            except Exception as e:
                logger.error(f"Error streaming event: {str(e)}")
                break
    
    async def _send_connection_event(self, connection: SSEConnection, last_event_id: Optional[str]):
        """Send connection established event."""
        event_type = SSEEventType.RECONNECTION_SUCCESS if last_event_id else SSEEventType.CONNECTION_ESTABLISHED
        
        await connection.send_event({
            "id": str(uuid.uuid4()),
            "event": event_type,
            "data": json.dumps({
                "connection_id": connection.connection_id,
                "project_id": connection.project_id,
                "timestamp": datetime.utcnow().isoformat(),
                "last_event_id": last_event_id,
                "server_time": datetime.utcnow().isoformat()
            }),
            "retry": 3000
        })
    
    def _format_sse_event(self, event: Dict[str, Any]) -> str:
        """Format event as SSE message."""
        lines = []
        
        if "id" in event:
            lines.append(f"id: {event['id']}")
        
        if "event" in event:
            ev = event["event"]
            try:
                # If Enum, use its value
                ev = ev.value  # type: ignore[attr-defined]
            except Exception:
                pass
            lines.append(f"event: {ev}")
        
        if "data" in event:
            # Handle multi-line data
            data_lines = str(event["data"]).split('\n')
            for line in data_lines:
                lines.append(f"data: {line}")
        
        if "retry" in event:
            lines.append(f"retry: {event['retry']}")
        
        lines.append("")  # Empty line to end event
        return "\n".join(lines) + "\n"
    
    def _should_send_heartbeat(self, connection: SSEConnection) -> bool:
        """Check if heartbeat should be sent."""
        time_since_heartbeat = (datetime.utcnow() - connection.last_heartbeat).total_seconds()
        return time_since_heartbeat >= self.heartbeat_interval
    
    async def _create_heartbeat_event(self, connection: SSEConnection) -> str:
        """Create heartbeat event."""
        event = {
            "id": str(uuid.uuid4()),
            "event": SSEEventType.HEARTBEAT,
            "data": json.dumps({
                "timestamp": datetime.utcnow().isoformat(),
                "connection_id": connection.connection_id,
                "events_sent": connection.event_count
            })
        }
        return self._format_sse_event(event)
    
    def _apply_privacy_redaction(self, data: Dict[str, Any], privacy_level: PrivacyLevel) -> Dict[str, Any]:
        """Apply privacy redaction based on level."""
        if privacy_level == PrivacyLevel.PUBLIC:
            return data
        
        redacted_data = data.copy()
        
        # Redaction patterns
        sensitive_keys = [
            "api_key", "secret", "token", "password", "credential",
            "vendor_id", "external_id", "provider_key", "auth_token"
        ]
        
        vendor_keys = [
            "vendor_response", "provider_data", "external_params",
            "api_params", "third_party_data"
        ]
        
        def redact_recursive(obj: Any, level: PrivacyLevel) -> Any:
            if isinstance(obj, dict):
                result = {}
                for key, value in obj.items():
                    key_lower = key.lower()
                    
                    # Always redact sensitive keys
                    if any(sensitive in key_lower for sensitive in sensitive_keys):
                        result[key] = "[REDACTED]"
                    # Redact vendor keys for internal+ levels
                    elif level in [PrivacyLevel.INTERNAL, PrivacyLevel.SENSITIVE, PrivacyLevel.CONFIDENTIAL]:
                        if any(vendor in key_lower for vendor in vendor_keys):
                            result[key] = "[REDACTED]"
                        else:
                            result[key] = redact_recursive(value, level)
                    else:
                        result[key] = redact_recursive(value, level)
                return result
            elif isinstance(obj, list):
                return [redact_recursive(item, level) for item in obj]
            elif isinstance(obj, str):
                # Redact URLs with sensitive parameters
                if level in [PrivacyLevel.INTERNAL, PrivacyLevel.SENSITIVE, PrivacyLevel.CONFIDENTIAL]:
                    obj = re.sub(r'([?&])(key|token|secret|auth)=[^&]*', r'\1\2=[REDACTED]', obj)
                return obj
            else:
                return obj
        
        return redact_recursive(redacted_data, privacy_level)
    
    async def _heartbeat_loop(self):
        """Background heartbeat loop."""
        while True:
            try:
                await asyncio.sleep(self.heartbeat_interval)
                
                # Send heartbeats to idle connections
                for connection in list(self.connections.values()):
                    if connection.is_active and self._should_send_heartbeat(connection):
                        await connection.send_event({
                            "id": str(uuid.uuid4()),
                            "event": SSEEventType.HEARTBEAT,
                            "data": json.dumps({
                                "timestamp": datetime.utcnow().isoformat(),
                                "connection_id": connection.connection_id
                            })
                        })
                        connection.last_heartbeat = datetime.utcnow()
                        
            except Exception as e:
                logger.error(f"Heartbeat loop error: {str(e)}")
    
    async def _cleanup_loop(self):
        """Background cleanup loop for stale connections."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                current_time = datetime.utcnow()
                stale_connections = []
                
                for connection_id, connection in self.connections.items():
                    time_since_heartbeat = (current_time - connection.last_heartbeat).total_seconds()
                    
                    if time_since_heartbeat > self.connection_timeout:
                        stale_connections.append(connection_id)
                
                # Clean up stale connections
                for connection_id in stale_connections:
                    connection = self.connections.pop(connection_id, None)
                    if connection:
                        connection.disconnect()
                        logger.info(f"Cleaned up stale SSE connection: {connection_id}")
                        
            except Exception as e:
                logger.error(f"Cleanup loop error: {str(e)}")
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        active_connections = sum(1 for conn in self.connections.values() if conn.is_active)
        
        project_stats = {}
        user_stats = {}
        
        for connection in self.connections.values():
            if connection.is_active:
                # Project stats
                project_id = connection.project_id
                if project_id not in project_stats:
                    project_stats[project_id] = 0
                project_stats[project_id] += 1
                
                # User stats
                user_id = connection.user_id
                if user_id not in user_stats:
                    user_stats[user_id] = 0
                user_stats[user_id] += 1
        
        return {
            "total_connections": len(self.connections),
            "active_connections": active_connections,
            "connections_by_project": project_stats,
            "connections_by_user": user_stats,
            "heartbeat_interval": self.heartbeat_interval,
            "connection_timeout": self.connection_timeout
        }


# Global SSE manager instance
sse_manager = SSEManager()



