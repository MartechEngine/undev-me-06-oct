"""
Cost & Freshness Chips Service - Phase 5.3

Provides per-issue cost and freshness data for dashboard chips with TTL tracking
and budget integration per subphase 05.3 specifications.
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.services.freshness_tracker import get_freshness_tracker
from app.crud import credit_reservation as reservation_crud
from app.core.logging import get_logger

logger = get_logger(__name__)


class CostFreshnessChipsService:
    """
    Service for cost and freshness chips display in dashboard issues table.
    Implements TTL tracking and budget integration per Phase 5.3.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.freshness_tracker = get_freshness_tracker(db)
    
    def get_issue_cost_chip(
        self,
        project_id: int,
        issue_id: str,
        scan_id: str
    ) -> Dict[str, Any]:
        """
        Get cost chip data for a specific issue.
        
        Args:
            project_id: Project ID
            issue_id: Issue ID
            scan_id: Scan ID
        
        Returns:
            Cost chip data with breakdown
        """
        try:
            # Mock cost data - will be replaced with real ledger queries
            mock_cost_data = {
                "total_credits": 12,
                "credits_breakdown": {
                    "crawl": 3,
                    "pagespeed": 5,
                    "gsc": 2,
                    "serp": 2
                },
                "credits_saved": 8,
                "cache_hits": 3,
                "last_refresh_cost": 12,
                "currency": "credits",
                "tooltip": "12 credits spent • 8 saved from cache • Last refresh: 12 credits"
            }
            
            return mock_cost_data
            
        except Exception as e:
            logger.error(f"Failed to get cost chip for issue {issue_id}: {str(e)}")
            return {
                "total_credits": 0,
                "credits_breakdown": {},
                "credits_saved": 0,
                "cache_hits": 0,
                "last_refresh_cost": 0,
                "currency": "credits",
                "tooltip": "Cost data unavailable"
            }
    
    def get_issue_freshness_chip(
        self,
        project_id: int,
        issue_id: str,
        scan_id: str
    ) -> Dict[str, Any]:
        """
        Get freshness chip data for a specific issue.
        
        Args:
            project_id: Project ID
            issue_id: Issue ID
            scan_id: Scan ID
        
        Returns:
            Freshness chip data with TTL information
        """
        try:
            # Get freshness data from tracker
            freshness_data = self.freshness_tracker.get_issue_freshness(
                project_id=project_id,
                issue_id=issue_id
            )
            
            # Calculate TTL remaining
            ttl_remaining = self._calculate_ttl_remaining(freshness_data)
            
            # Determine chip color and state
            chip_state = self._get_chip_state(ttl_remaining, freshness_data.get("state", "unknown"))
            
            return {
                "state": freshness_data.get("state", "unknown"),
                "ttl_remaining_seconds": ttl_remaining,
                "ttl_remaining_human": self._format_ttl_human(ttl_remaining),
                "last_updated": freshness_data.get("last_updated", datetime.now(timezone.utc).isoformat()),
                "policy_name": freshness_data.get("policy_name", "default"),
                "chip_color": chip_state["color"],
                "chip_variant": chip_state["variant"],
                "tooltip": self._build_freshness_tooltip(freshness_data, ttl_remaining),
                "can_force_refresh": ttl_remaining < 300,  # Allow force refresh if TTL < 5 minutes
                "fallback_reason": freshness_data.get("fallback_reason")
            }
            
        except Exception as e:
            logger.error(f"Failed to get freshness chip for issue {issue_id}: {str(e)}")
            return {
                "state": "unavailable",
                "ttl_remaining_seconds": 0,
                "ttl_remaining_human": "Unknown",
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "policy_name": "unknown",
                "chip_color": "gray",
                "chip_variant": "outline",
                "tooltip": "Freshness data unavailable",
                "can_force_refresh": False
            }
    
    def get_bulk_cost_freshness_data(
        self,
        project_id: int,
        issue_ids: List[str],
        scan_id: str
    ) -> Dict[str, Dict[str, Any]]:
        """
        Get cost and freshness data for multiple issues in bulk for performance.
        
        Args:
            project_id: Project ID
            issue_ids: List of issue IDs
            scan_id: Scan ID
        
        Returns:
            Dictionary mapping issue_id to combined cost/freshness data
        """
        try:
            bulk_data = {}
            
            for issue_id in issue_ids:
                cost_data = self.get_issue_cost_chip(project_id, issue_id, scan_id)
                freshness_data = self.get_issue_freshness_chip(project_id, issue_id, scan_id)
                
                bulk_data[issue_id] = {
                    "cost": cost_data,
                    "freshness": freshness_data
                }
            
            return bulk_data
            
        except Exception as e:
            logger.error(f"Failed to get bulk cost/freshness data: {str(e)}")
            return {}
    
    def get_project_budget_status(self, project_id: int, user_id: int) -> Dict[str, Any]:
        """
        Get current budget status for project to determine refresh availability.
        
        Args:
            project_id: Project ID
            user_id: User ID
        
        Returns:
            Budget status information
        """
        try:
            # Mock budget data - will be replaced with real budget queries
            mock_budget_status = {
                "credits_available": 150,
                "credits_reserved": 25,
                "credits_committed": 75,
                "monthly_limit": 500,
                "monthly_used": 275,
                "can_force_refresh": True,
                "force_refresh_cost_estimate": 15,
                "budget_warning_threshold": 0.8,
                "is_over_budget": False,
                "next_reset_date": (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()
            }
            
            return mock_budget_status
            
        except Exception as e:
            logger.error(f"Failed to get budget status for project {project_id}: {str(e)}")
            return {
                "credits_available": 0,
                "can_force_refresh": False,
                "is_over_budget": True
            }
    
    def _calculate_ttl_remaining(self, freshness_data: Dict[str, Any]) -> int:
        """Calculate TTL remaining in seconds."""
        try:
            last_updated_str = freshness_data.get("last_updated")
            ttl_seconds = freshness_data.get("ttl_seconds", 3600)
            
            if not last_updated_str:
                return 0
            
            last_updated = datetime.fromisoformat(last_updated_str.replace('Z', '+00:00'))
            expires_at = last_updated + timedelta(seconds=ttl_seconds)
            remaining = (expires_at - datetime.now(timezone.utc)).total_seconds()
            
            return max(0, int(remaining))
            
        except Exception:
            return 0
    
    def _get_chip_state(self, ttl_remaining: int, state: str) -> Dict[str, str]:
        """Get chip visual state based on TTL and freshness state."""
        if state == "fresh" and ttl_remaining > 1800:  # > 30 minutes
            return {"color": "green", "variant": "solid"}
        elif state == "fresh" and ttl_remaining > 300:  # > 5 minutes
            return {"color": "yellow", "variant": "solid"}
        elif state == "stale":
            return {"color": "orange", "variant": "outline"}
        elif state == "degraded":
            return {"color": "red", "variant": "outline"}
        else:  # unavailable
            return {"color": "gray", "variant": "outline"}
    
    def _format_ttl_human(self, ttl_seconds: int) -> str:
        """Format TTL in human-readable format."""
        if ttl_seconds <= 0:
            return "Expired"
        elif ttl_seconds < 60:
            return f"{ttl_seconds}s"
        elif ttl_seconds < 3600:
            minutes = ttl_seconds // 60
            return f"{minutes}m"
        else:
            hours = ttl_seconds // 3600
            minutes = (ttl_seconds % 3600) // 60
            if minutes > 0:
                return f"{hours}h {minutes}m"
            else:
                return f"{hours}h"
    
    def _build_freshness_tooltip(self, freshness_data: Dict[str, Any], ttl_remaining: int) -> str:
        """Build tooltip text for freshness chip."""
        state = freshness_data.get("state", "unknown")
        policy_name = freshness_data.get("policy_name", "default")
        last_updated = freshness_data.get("last_updated", "unknown")
        
        tooltip_parts = [
            f"State: {state.title()}",
            f"Policy: {policy_name}",
            f"TTL remaining: {self._format_ttl_human(ttl_remaining)}",
            f"Last updated: {last_updated[:19] if last_updated != 'unknown' else 'unknown'}"
        ]
        
        fallback_reason = freshness_data.get("fallback_reason")
        if fallback_reason:
            tooltip_parts.append(f"Fallback: {fallback_reason}")
        
        return " • ".join(tooltip_parts)


def get_cost_freshness_chips_service(db: Session) -> CostFreshnessChipsService:
    """Factory function to get CostFreshnessChipsService instance."""
    return CostFreshnessChipsService(db)




