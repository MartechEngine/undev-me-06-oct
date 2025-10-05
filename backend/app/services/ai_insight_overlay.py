"""
AI Insight Overlay Service - Phase 6.0

Provides AI-powered visual insights using Gemini Vision models
for screenshot analysis and coordinate-based annotations.
"""
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import base64
import json
from sqlalchemy.orm import Session

from app.core.logging import get_logger

logger = get_logger(__name__)


class AIInsightOverlayService:
    """
    Service for AI-powered insight generation using vision-capable models.
    Implements coordinate-based annotations for frontend overlay rendering.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    async def analyze_screenshot(
        self,
        screenshot_data: bytes,
        page_url: str,
        analysis_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Analyze screenshot using Gemini Vision API for insights.
        
        Args:
            screenshot_data: Raw screenshot image data
            page_url: URL of the page being analyzed
            analysis_types: Types of analysis to perform (performance, accessibility, seo)
        
        Returns:
            Dictionary with AI-generated insights and coordinates
        """
        try:
            if analysis_types is None:
                analysis_types = ["performance", "accessibility", "seo"]
            
            # Encode screenshot for API
            screenshot_b64 = base64.b64encode(screenshot_data).decode('utf-8')
            
            # Prepare Gemini Vision prompt
            prompt = self._build_analysis_prompt(page_url, analysis_types)
            
            # Call Gemini Vision API through gateway
            vision_response = await self._call_gemini_vision(
                image_data=screenshot_b64,
                prompt=prompt
            )
            
            # Parse and structure insights
            insights = self._parse_vision_response(vision_response)
            
            # Generate coordinate annotations
            annotations = self._generate_annotations(insights)
            
            return {
                "page_url": page_url,
                "analysis_types": analysis_types,
                "insights": insights,
                "annotations": annotations,
                "model_version": "gemini-pro-vision-1.0",
                "analyzed_at": datetime.now(timezone.utc).isoformat(),
                "confidence_threshold": 0.7
            }
            
        except Exception as e:
            logger.error(f"Error analyzing screenshot: {str(e)}")
            # Return fallback mock insights
            return self._get_fallback_insights(page_url, analysis_types)
    
    async def batch_analyze_screenshots(
        self,
        screenshots: List[Dict[str, Any]],
        analysis_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple screenshots in batch for efficiency.
        
        Args:
            screenshots: List of screenshot data dictionaries
            analysis_types: Types of analysis to perform
        
        Returns:
            List of analysis results
        """
        try:
            results = []
            
            for screenshot in screenshots:
                if len(results) >= 10:  # Limit batch size
                    break
                
                analysis = await self.analyze_screenshot(
                    screenshot_data=screenshot.get("data", b""),
                    page_url=screenshot.get("url", ""),
                    analysis_types=analysis_types
                )
                results.append(analysis)
            
            return results
            
        except Exception as e:
            logger.error(f"Error in batch screenshot analysis: {str(e)}")
            return []
    
    def _build_analysis_prompt(self, page_url: str, analysis_types: List[str]) -> str:
        """Build comprehensive analysis prompt for Gemini Vision."""
        base_prompt = f"""
        Analyze this webpage screenshot from {page_url} and identify issues in the following areas:
        
        """
        
        if "performance" in analysis_types:
            base_prompt += """
            PERFORMANCE ANALYSIS:
            - Identify large images that could slow loading
            - Spot render-blocking elements above the fold
            - Look for excessive visual content density
            - Check for Core Web Vitals issues (LCP, CLS indicators)
            
            """
        
        if "accessibility" in analysis_types:
            base_prompt += """
            ACCESSIBILITY ANALYSIS:
            - Find images without proper alt text indicators
            - Identify low contrast text/background combinations
            - Spot missing form labels or button descriptions
            - Check for keyboard navigation issues
            
            """
        
        if "seo" in analysis_types:
            base_prompt += """
            SEO ANALYSIS:
            - Evaluate heading structure and hierarchy
            - Check for missing or poor meta descriptions
            - Identify content that could be better optimized
            - Look for internal linking opportunities
            
            """
        
        base_prompt += """
        For each issue found, provide:
        1. Exact pixel coordinates (x, y, width, height) of the problematic element
        2. Issue severity (high, medium, low)
        3. Specific description of the problem
        4. Actionable fix recommendation
        5. Confidence score (0.0-1.0)
        
        Return results as structured JSON with this format:
        {
            "insights": [
                {
                    "type": "performance|accessibility|seo",
                    "title": "Brief issue title",
                    "description": "Detailed description",
                    "severity": "high|medium|low",
                    "confidence": 0.85,
                    "coordinates": {"x": 100, "y": 200, "width": 300, "height": 150},
                    "suggested_fix": "Specific actionable recommendation",
                    "impact_score": 7.5
                }
            ]
        }
        """
        
        return base_prompt
    
    async def _call_gemini_vision(self, image_data: str, prompt: str) -> Dict[str, Any]:
        """Call Gemini Vision API through external gateway."""
        try:
            # Mock Gemini Vision API call - will be replaced with real integration
            mock_response = {
                "insights": [
                    {
                        "type": "performance",
                        "title": "Large Hero Image",
                        "description": "Hero image is 1.2MB and causing slow LCP",
                        "severity": "high",
                        "confidence": 0.92,
                        "coordinates": {"x": 150, "y": 200, "width": 800, "height": 400},
                        "suggested_fix": "Compress to WebP format, target <500KB",
                        "impact_score": 8.5
                    },
                    {
                        "type": "accessibility",
                        "title": "Missing Alt Text",
                        "description": "Product images lack descriptive alt attributes",
                        "severity": "medium",
                        "confidence": 0.88,
                        "coordinates": {"x": 300, "y": 600, "width": 200, "height": 150},
                        "suggested_fix": "Add descriptive alt text for all product images",
                        "impact_score": 6.2
                    },
                    {
                        "type": "seo",
                        "title": "H1 Optimization Opportunity",
                        "description": "H1 tag could include target keywords",
                        "severity": "low",
                        "confidence": 0.75,
                        "coordinates": {"x": 100, "y": 50, "width": 600, "height": 80},
                        "suggested_fix": "Include primary keyword in H1 tag",
                        "impact_score": 4.8
                    }
                ]
            }
            
            return mock_response
            
        except Exception as e:
            logger.error(f"Error calling Gemini Vision API: {str(e)}")
            raise
    
    def _parse_vision_response(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse and validate Gemini Vision API response."""
        try:
            insights = response.get("insights", [])
            
            # Validate and clean insights
            validated_insights = []
            for insight in insights:
                if self._validate_insight(insight):
                    # Add unique ID
                    insight["id"] = f"insight_{len(validated_insights) + 1}"
                    validated_insights.append(insight)
            
            return validated_insights
            
        except Exception as e:
            logger.error(f"Error parsing vision response: {str(e)}")
            return []
    
    def _validate_insight(self, insight: Dict[str, Any]) -> bool:
        """Validate insight structure and data quality."""
        required_fields = ["type", "title", "description", "severity", "confidence", "coordinates"]
        
        # Check required fields
        for field in required_fields:
            if field not in insight:
                return False
        
        # Validate coordinates
        coords = insight.get("coordinates", {})
        coord_fields = ["x", "y", "width", "height"]
        for field in coord_fields:
            if field not in coords or not isinstance(coords[field], (int, float)):
                return False
        
        # Validate confidence score
        confidence = insight.get("confidence", 0)
        if not isinstance(confidence, (int, float)) or confidence < 0.5:
            return False
        
        return True
    
    def _generate_annotations(self, insights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate coordinate annotations for frontend overlay rendering."""
        try:
            annotations = []
            
            for insight in insights:
                if "coordinates" in insight:
                    annotation = {
                        "id": f"annotation_{insight['id']}",
                        "insight_id": insight["id"],
                        "type": "highlight",
                        "coordinates": insight["coordinates"],
                        "style": {
                            "border_color": self._get_severity_color(insight["severity"]),
                            "border_width": 2,
                            "opacity": 0.8,
                            "animation": "pulse" if insight["severity"] == "high" else "none",
                            "z_index": 1000
                        },
                        "tooltip": {
                            "title": insight["title"],
                            "description": insight["description"][:100] + "...",
                            "position": "auto",
                            "severity": insight["severity"]
                        },
                        "interaction": {
                            "clickable": True,
                            "hover_effect": True,
                            "show_details_on_click": True
                        }
                    }
                    annotations.append(annotation)
            
            return annotations
            
        except Exception as e:
            logger.error(f"Error generating annotations: {str(e)}")
            return []
    
    def _get_severity_color(self, severity: str) -> str:
        """Get color code for severity level."""
        color_map = {
            "high": "#FF4444",
            "medium": "#FF8800", 
            "low": "#44AA44"
        }
        return color_map.get(severity, "#888888")
    
    def _get_fallback_insights(self, page_url: str, analysis_types: List[str]) -> Dict[str, Any]:
        """Return fallback insights when AI analysis fails."""
        return {
            "page_url": page_url,
            "analysis_types": analysis_types,
            "insights": [],
            "annotations": [],
            "model_version": "fallback",
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
            "error": "AI analysis temporarily unavailable",
            "confidence_threshold": 0.0
        }
    
    def get_insight_recommendations(self, insights: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate prioritized recommendations based on insights."""
        try:
            # Sort insights by impact score and severity
            sorted_insights = sorted(
                insights,
                key=lambda x: (
                    {"high": 3, "medium": 2, "low": 1}.get(x.get("severity", "low"), 1),
                    x.get("impact_score", 0)
                ),
                reverse=True
            )
            
            recommendations = {
                "priority_fixes": sorted_insights[:3],
                "quick_wins": [
                    insight for insight in sorted_insights
                    if insight.get("severity") == "low" and insight.get("impact_score", 0) > 5
                ],
                "accessibility_critical": [
                    insight for insight in sorted_insights
                    if insight.get("type") == "accessibility" and insight.get("severity") == "high"
                ],
                "performance_impact": [
                    insight for insight in sorted_insights
                    if insight.get("type") == "performance" and insight.get("impact_score", 0) > 7
                ],
                "total_issues": len(insights),
                "avg_confidence": sum(i.get("confidence", 0) for i in insights) / len(insights) if insights else 0
            }
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return {"error": "Failed to generate recommendations"}




