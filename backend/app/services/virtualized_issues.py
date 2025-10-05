"""
Virtualized Issues Table Service - Phase 5.1

Provides optimized backend support for large issues tables with filtering,
sorting, and pagination for dashboard performance.
"""
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.schemas.dcs_results import IssueSeverity, FreshnessState, Issue
from app.crud import scan_issue as crud_scan_issue

logger = get_logger(__name__)


class VirtualizedIssuesService:
    """
    Service for handling large issues tables with virtualization support.
    Implements server-side filtering, sorting, and pagination for performance.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_issues_page(
        self,
        project_id: int,
        scan_id: str,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        """
        Get a paginated page of issues with server-side filtering and sorting.
        
        Args:
            project_id: Project ID for authorization
            scan_id: Scan ID to get issues for
            page: Page number (1-based)
            page_size: Number of items per page
            filters: Dictionary of filters to apply
            sort_by: Column to sort by
            sort_order: "asc" or "desc"
        
        Returns:
            Dictionary with paginated issues and metadata
        """
        try:
            skip = (page - 1) * page_size
            db_issues = crud_scan_issue.list_issues_for_scan(
                db=self.db,
                scan_id=scan_id,
                skip=skip,
                limit=page_size,
                filters=filters,
                sort_by=sort_by,
                sort_order=sort_order,
            )

            # TODO: Add sorting logic here once the data model is finalized

            total_count_query = self.db.query(func.count(crud_scan_issue.ScanIssue.id)).filter(crud_scan_issue.ScanIssue.scan_id == scan_id)
            if filters:
                if 'pillar' in filters:
                    total_count_query = total_count_query.filter(crud_scan_issue.ScanIssue.pillar == filters['pillar'])
                if 'severity' in filters:
                    total_count_query = total_count_query.filter(crud_scan_issue.ScanIssue.severity == filters['severity'])
            
            total_count = total_count_query.scalar()

            paginated_issues = [
                Issue(
                    id=str(i.id),
                    name=i.issue_name,
                    pillar=i.pillar,
                    severity=IssueSeverity(i.severity.value) if hasattr(i.severity, "value") else IssueSeverity(str(i.severity)),
                    freshness_state=FreshnessState.FRESH,  # Placeholder until freshness integration
                    affected_pages_count=i.affected_pages_count,
                    key_metrics=i.key_metrics or [],
                    description=i.description,
                    why_it_matters=i.why_it_matters,
                    how_calculated="", # Placeholder
                    example_pages=i.example_pages or [],
                    suggested_actions=[], # Placeholder
                    estimated_impact="", # Placeholder
                    effort_level="medium" # Placeholder
                ) for i in db_issues
            ]
            
            return {
                "issues": paginated_issues,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_count": total_count,
                    "total_pages": (total_count + page_size - 1) // page_size,
                    "has_next": (skip + page_size) < total_count,
                    "has_prev": page > 1
                },
                "applied_filters": filters or {},
                "sort": {
                    "sort_by": sort_by,
                    "sort_order": sort_order
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get issues page for scan {scan_id}: {str(e)}")
            return {
                "issues": [],
                "pagination": {
                    "page": 1,
                    "page_size": page_size,
                    "total_count": 0,
                    "total_pages": 0,
                    "has_next": False,
                    "has_prev": False
                },
                "applied_filters": {},
                "sort": {}
            }
    
    def get_filter_options(self, project_id: int, scan_id: str) -> Dict[str, List[str]]:
        """
        Get available filter options for the issues table.
        
        Args:
            project_id: Project ID
            scan_id: Scan ID
        
        Returns:
            Dictionary of filter options
        """
        try:
            # Mock filter options - will be replaced with real data
            return {
                "pillars": ["Technical", "Content", "Authority", "Experience", "Schema"],
                "severities": ["critical", "high", "medium", "low"],
                "freshness_states": ["fresh", "stale", "degraded", "unavailable"],
                "issue_types": [
                    "slow_page_load",
                    "missing_meta_description", 
                    "missing_title_tags",
                    "broken_links",
                    "missing_alt_text",
                    "duplicate_content",
                    "poor_mobile_experience",
                    "missing_structured_data"
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to get filter options for scan {scan_id}: {str(e)}")
            return {}
    
    def get_bulk_actions_options(self, project_id: int) -> List[Dict[str, Any]]:
        """
        Get available bulk actions for selected issues.
        
        Args:
            project_id: Project ID
        
        Returns:
            List of available bulk actions
        """
        return [
            {
                "id": "generate_action_plan",
                "label": "Generate Action Plan",
                "description": "Create a comprehensive action plan for selected issues",
                "requires_approval": False,
                "estimated_cost": 5
            },
            {
                "id": "export_csv",
                "label": "Export to CSV",
                "description": "Export selected issues to CSV file",
                "requires_approval": False,
                "estimated_cost": 0
            },
            {
                "id": "mark_ignored",
                "label": "Mark as Ignored",
                "description": "Mark selected issues as ignored for future scans",
                "requires_approval": False,
                "estimated_cost": 0
            },
            {
                "id": "schedule_fix",
                "label": "Schedule for Fix",
                "description": "Add selected issues to project backlog",
                "requires_approval": False,
                "estimated_cost": 0
            }
        ]
    
    
    def _sort_issues(self, issues: List[Dict[str, Any]], sort_by: str, reverse: bool) -> List[Dict[str, Any]]:
        """Sort issues by specified field."""
        sort_key_map = {
            "name": lambda x: x["name"],
            "pillar": lambda x: x["pillar"],
            "severity": lambda x: ["critical", "high", "medium", "low"].index(x["severity"]),
            "affected_pages": lambda x: x["affected_pages_count"],
            "metric_value": lambda x: x["key_metric_value"],
            "created_at": lambda x: x["created_at"]
        }
        
        if sort_by in sort_key_map:
            return sorted(issues, key=sort_key_map[sort_by], reverse=reverse)
        
        return issues


def get_virtualized_issues_service(db: Session) -> VirtualizedIssuesService:
    """Factory function to get VirtualizedIssuesService instance."""
    return VirtualizedIssuesService(db)




