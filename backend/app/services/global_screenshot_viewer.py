"""
Global Screenshot Viewer Service - Phase 6.0

Provides visual-first Site Audit experience and On-Page Checker functionality
with AI-powered insight overlays and coordinate annotations.
"""
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.models.crawled_page import CrawledPage
from app.models.scan_result import ScanResult
from app.services.signed_urls import generate_signed_url
from app.core.logging import get_logger

logger = get_logger(__name__)


class GlobalScreenshotViewerService:
    """
    Service for global screenshot viewing with AI-powered insights.
    Implements Phase 6.0 specifications for visual-first Site Audit experience.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_page_screenshots(
        self,
        project_id: int,
        page_id: int,
        include_ai_insights: bool = True
    ) -> Dict[str, Any]:
        """
        Get screenshots for a specific page with optional AI insights.
        
        Args:
            project_id: Project ID for authorization
            page_id: Page ID to get screenshots for
            include_ai_insights: Whether to include AI-generated insights
        
        Returns:
            Dictionary with screenshot data and AI insights
        """
        try:
            # Get page data
            page = self.db.query(CrawledPage).filter(
                and_(
                    CrawledPage.id == page_id,
                    CrawledPage.project_id == project_id
                )
            ).first()
            
            if not page:
                raise ValueError(f"Page {page_id} not found for project {project_id}")
            
            # Get latest scan results for this page
            scan_results = self.db.query(ScanResult).filter(
                and_(
                    ScanResult.project_id == project_id,
                    ScanResult.url == page.url
                )
            ).order_by(desc(ScanResult.created_at)).limit(5).all()
            
            screenshots_data = {
                "page_id": page_id,
                "url": page.url,
                "title": page.title,
                "screenshots": [],
                "ai_insights": [] if include_ai_insights else None,
                "annotations": [],
                "metadata": {
                    "last_crawled": page.created_at.isoformat() if page.created_at else None,
                    "scan_count": len(scan_results),
                    "page_status": page.status_code
                }
            }
            
            # Process screenshots from scan results
            for scan_result in scan_results:
                screenshot_info = self._extract_screenshot_info(scan_result)
                if screenshot_info:
                    screenshots_data["screenshots"].append(screenshot_info)
            
            # Add AI insights if requested
            if include_ai_insights:
                ai_insights = self._generate_ai_insights(page, scan_results)
                screenshots_data["ai_insights"] = ai_insights
                
                # Add coordinate annotations for insights
                annotations = self._generate_coordinate_annotations(ai_insights)
                screenshots_data["annotations"] = annotations
            
            return screenshots_data
            
        except Exception as e:
            logger.error(f"Error getting page screenshots: {str(e)}")
            raise
    
    def get_bulk_screenshots(
        self,
        project_id: int,
        page_ids: List[int],
        screenshot_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get screenshots for multiple pages efficiently.
        
        Args:
            project_id: Project ID for authorization
            page_ids: List of page IDs to get screenshots for
            screenshot_types: Optional filter for screenshot types
        
        Returns:
            Dictionary with bulk screenshot data
        """
        try:
            bulk_data = {
                "project_id": project_id,
                "pages": [],
                "total_screenshots": 0,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Get pages in batch
            pages = self.db.query(CrawledPage).filter(
                and_(
                    CrawledPage.id.in_(page_ids),
                    CrawledPage.project_id == project_id
                )
            ).all()
            
            for page in pages:
                page_screenshots = self.get_page_screenshots(
                    project_id, 
                    page.id, 
                    include_ai_insights=False  # Skip AI for bulk operations
                )
                
                # Filter by screenshot types if specified
                if screenshot_types:
                    filtered_screenshots = [
                        s for s in page_screenshots["screenshots"]
                        if s.get("type") in screenshot_types
                    ]
                    page_screenshots["screenshots"] = filtered_screenshots
                
                bulk_data["pages"].append(page_screenshots)
                bulk_data["total_screenshots"] += len(page_screenshots["screenshots"])
            
            return bulk_data
            
        except Exception as e:
            logger.error(f"Error getting bulk screenshots: {str(e)}")
            raise
    
    def _extract_screenshot_info(self, scan_result: ScanResult) -> Optional[Dict[str, Any]]:
        """Extract screenshot information from scan result."""
        try:
            # Mock screenshot extraction - will be replaced with real artifact parsing
            screenshot_info = {
                "scan_id": scan_result.scan_id,
                "type": "pagespeed",  # or "crawl", "lighthouse", etc.
                "url": None,  # Will be populated with signed URL
                "timestamp": scan_result.created_at.isoformat() if scan_result.created_at else None,
                "dimensions": {"width": 1200, "height": 800},
                "device_type": "desktop",
                "quality_score": 85,
                "file_size": "245KB"
            }
            
            # Generate signed URL for screenshot access
            if scan_result.scan_id:
                screenshot_key = f"screenshots/{scan_result.scan_id}/desktop.png"
                url, _expires_at = generate_signed_url(
                    uri=screenshot_key,
                    ttl_seconds=300  # 5 minutes
                )
                screenshot_info["url"] = url
            
            return screenshot_info
            
        except Exception as e:
            logger.warning(f"Error extracting screenshot info: {str(e)}")
            return None
    
    def _generate_ai_insights(
        self, 
        page: CrawledPage, 
        scan_results: List[ScanResult]
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered insights for the page screenshots."""
        try:
            # Mock AI insights - will be replaced with real Gemini Vision API calls
            insights = [
                {
                    "id": "insight_1",
                    "type": "performance",
                    "title": "Large Contentful Paint Issue",
                    "description": "The hero image is causing slow LCP. Consider optimizing image size and format.",
                    "severity": "high",
                    "confidence": 0.92,
                    "coordinates": {"x": 150, "y": 200, "width": 800, "height": 400},
                    "suggested_fix": "Compress hero image and use WebP format",
                    "impact_score": 8.5
                },
                {
                    "id": "insight_2",
                    "type": "accessibility",
                    "title": "Missing Alt Text",
                    "description": "Multiple images lack descriptive alt text for screen readers.",
                    "severity": "medium",
                    "confidence": 0.88,
                    "coordinates": {"x": 300, "y": 600, "width": 200, "height": 150},
                    "suggested_fix": "Add descriptive alt text to all images",
                    "impact_score": 6.2
                },
                {
                    "id": "insight_3",
                    "type": "seo",
                    "title": "H1 Tag Optimization",
                    "description": "H1 tag could be more descriptive and keyword-focused.",
                    "severity": "low",
                    "confidence": 0.75,
                    "coordinates": {"x": 100, "y": 50, "width": 600, "height": 80},
                    "suggested_fix": "Revise H1 to include primary target keyword",
                    "impact_score": 4.8
                }
            ]
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating AI insights: {str(e)}")
            return []
    
    def _generate_coordinate_annotations(
        self, 
        ai_insights: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate coordinate annotations for frontend overlay rendering."""
        try:
            annotations = []
            
            for insight in ai_insights:
                if "coordinates" in insight:
                    annotation = {
                        "id": f"annotation_{insight['id']}",
                        "insight_id": insight["id"],
                        "type": "highlight",
                        "coordinates": insight["coordinates"],
                        "style": {
                            "border_color": self._get_severity_color(insight["severity"]),
                            "border_width": 2,
                            "opacity": 0.7,
                            "animation": "pulse" if insight["severity"] == "high" else "none"
                        },
                        "tooltip": {
                            "title": insight["title"],
                            "description": insight["description"][:100] + "...",
                            "position": "top"
                        }
                    }
                    annotations.append(annotation)
            
            return annotations
            
        except Exception as e:
            logger.error(f"Error generating coordinate annotations: {str(e)}")
            return []
    
    def _get_severity_color(self, severity: str) -> str:
        """Get color code for severity level."""
        color_map = {
            "high": "#FF4444",
            "medium": "#FF8800",
            "low": "#44AA44"
        }
        return color_map.get(severity, "#888888")
    
    def get_screenshot_stats(self, project_id: int) -> Dict[str, Any]:
        """Get statistics about screenshots for a project."""
        try:
            # Get page count
            page_count = self.db.query(CrawledPage).filter(
                CrawledPage.project_id == project_id
            ).count()
            
            # Get scan count
            scan_count = self.db.query(ScanResult).filter(
                ScanResult.project_id == project_id
            ).count()
            
            # Mock screenshot statistics
            stats = {
                "project_id": project_id,
                "total_pages": page_count,
                "total_scans": scan_count,
                "screenshots_available": page_count * 2,  # Assume 2 screenshots per page
                "ai_insights_generated": page_count * 3,  # Assume 3 insights per page
                "storage_used": "1.2GB",
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting screenshot stats: {str(e)}")
            raise




