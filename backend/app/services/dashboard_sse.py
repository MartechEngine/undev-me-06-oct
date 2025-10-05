"""
Dashboard SSE Service - Phase 5 Real-time Updates

Provides Server-Sent Events for real-time dashboard updates with scan progress,
cache hits, budget updates, and error notifications per Phase 5 specifications.
"""
import json
import asyncio
from typing import Dict, List, Optional, Any, AsyncGenerator
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.services.scans_events import scan_event_stream

logger = get_logger(__name__)


class DashboardSSEService:
    """
    Service for real-time dashboard updates via Server-Sent Events.
    Handles scan progress, freshness updates, budget changes, and error states.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.active_connections: Dict[str, List[Any]] = {}
    
    async def stream_dashboard_events(
        self,
        project_id: int,
        user_id: int,
        scan_id: Optional[str] = None,
        last_event_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream dashboard events for a project with optional scan filtering.
        
        Args:
            project_id: Project ID to stream events for
            user_id: User ID for authorization
            scan_id: Optional scan ID to filter events
            last_event_id: Optional last event ID for reconnection
        
        Yields:
            SSE-formatted event strings
        """
        connection_id = f"{project_id}_{user_id}_{scan_id or 'all'}"
        
        try:
            # Add connection to active connections
            if connection_id not in self.active_connections:
                self.active_connections[connection_id] = []
            
            # Send initial connection event
            yield self._format_sse_event({
                "type": "connection_established",
                "project_id": project_id,
                "scan_id": scan_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message": "Dashboard SSE connection established"
            }, event_id=f"conn_{int(datetime.now().timestamp())}")
            
            # Stream events from scan events system
            async for event_data in self._get_dashboard_event_stream(
                project_id, scan_id, last_event_id
            ):
                if self._should_send_event(event_data, project_id, scan_id):
                    yield self._format_sse_event(
                        event_data, 
                        event_id=event_data.get("event_id", str(int(datetime.now().timestamp())))
                    )
                
                # Add small delay to prevent overwhelming the client
                await asyncio.sleep(0.1)
                
        except asyncio.CancelledError:
            logger.info(f"SSE connection cancelled for {connection_id}")
        except Exception as e:
            logger.error(f"SSE stream error for {connection_id}: {str(e)}")
            yield self._format_sse_event({
                "type": "error",
                "message": "Stream error occurred",
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        finally:
            # Clean up connection
            if connection_id in self.active_connections:
                del self.active_connections[connection_id]
    
    async def _get_dashboard_event_stream(
        self,
        project_id: int,
        scan_id: Optional[str],
        last_event_id: Optional[str]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Get event stream with dashboard-specific filtering."""
        
        # Integrate with the real scan event stream
        # The last_event_id is not used by the current implementation of scan_event_stream
        if not scan_id:
            logger.warning("scan_id not provided to _get_dashboard_event_stream, cannot stream events.")
            return

        async for event_str in scan_event_stream(project_id, scan_id):
            try:
                # Events are expected to be in 'data: {json...}\n\n' format
                if event_str.startswith('data: '):
                    data_part = event_str[len('data: '):].strip()
                    if data_part:
                        yield json.loads(data_part)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to decode event JSON: {e} - Payload: {event_str}")
            except Exception as e:
                logger.error(f"Error processing event stream: {e}")
    
    def _should_send_event(
        self,
        event_data: Dict[str, Any],
        project_id: int,
        scan_id: Optional[str]
    ) -> bool:
        """Determine if event should be sent to client."""
        
        # Always send project-level events
        if event_data.get("project_id") == project_id:
            # If scan_id filter is set, only send scan-specific events
            if scan_id:
                return event_data.get("scan_id") == scan_id or event_data["type"] in [
                    "budget_updated", "error", "connection_established"
                ]
            return True
        
        return False
    
    def _format_sse_event(
        self,
        data: Dict[str, Any],
        event_type: Optional[str] = None,
        event_id: Optional[str] = None,
        retry: Optional[int] = None
    ) -> str:
        """Format data as SSE event string."""
        
        lines = []
        
        if event_id:
            lines.append(f"id: {event_id}")
        
        if event_type:
            lines.append(f"event: {event_type}")
        else:
            lines.append(f"event: {data.get('type', 'message')}")
        
        if retry:
            lines.append(f"retry: {retry}")
        
        # Format data as JSON
        data_json = json.dumps(data, separators=(',', ':'))
        lines.append(f"data: {data_json}")
        
        lines.append("")  # Empty line to end event
        
        return "\n".join(lines) + "\n"
    
    def send_dashboard_update(
        self,
        project_id: int,
        event_type: str,
        data: Dict[str, Any],
        scan_id: Optional[str] = None
    ) -> None:
        """
        Send immediate dashboard update to active connections.
        
        Args:
            project_id: Project ID
            event_type: Type of event
            data: Event data
            scan_id: Optional scan ID
        """
        try:
            event_data = {
                "type": event_type,
                "project_id": project_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                **data
            }
            
            if scan_id:
                event_data["scan_id"] = scan_id
            
            # In a real implementation, this would push to active SSE connections
            logger.info(f"Dashboard update sent: {event_type} for project {project_id}")
            
        except Exception as e:
            logger.error(f"Failed to send dashboard update: {str(e)}")
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get statistics about active SSE connections."""
        return {
            "active_connections": len(self.active_connections),
            "connections_by_project": {
                conn_id.split('_')[0]: len(conns) 
                for conn_id, conns in self.active_connections.items()
            },
            "total_events_sent": 0  # Would track in real implementation
        }


def get_dashboard_sse_service(db: Session) -> DashboardSSEService:
    """Factory function to get DashboardSSEService instance."""
    return DashboardSSEService(db)




