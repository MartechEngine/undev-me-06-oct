"""
Confidence Scorer
Calculates confidence scores for data from different sources and fallback mechanisms.
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum

from app.core.logging import get_logger
from app.services.api_resilience.types import DataSource, FallbackTier

logger = get_logger(__name__)


class DataQuality(Enum):
    EXCELLENT = "excellent"  # 90-100%
    GOOD = "good"           # 75-90%
    FAIR = "fair"           # 60-75%
    POOR = "poor"           # 40-60%
    VERY_POOR = "very_poor" # 20-40%


class ConfidenceScorer:
    """Calculates confidence scores for different data sources and scenarios."""
    
    def __init__(self):
        # Base confidence scores by tier
        self.tier_confidence = {
            FallbackTier.PRIMARY: 0.95,
            FallbackTier.SECONDARY: 0.85,
            FallbackTier.TERTIARY: 0.70,
            FallbackTier.QUATERNARY: 0.45
        }
        
        # Data freshness impact on confidence
        self.freshness_decay = {
            "immediate": 1.0,      # < 1 hour
            "recent": 0.95,        # 1-24 hours
            "daily": 0.90,         # 1-7 days
            "weekly": 0.80,        # 7-30 days
            "monthly": 0.60,       # 30-90 days
            "stale": 0.30          # > 90 days
        }
        
        logger.info("Confidence scorer initialized")
    
    def calculate_source_confidence(
        self,
        source: DataSource,
        data: Any,
        execution_time_ms: float,
        data_age_hours: Optional[float] = None
    ) -> float:
        """Calculate confidence score for data from a specific source."""
        
        # Start with base confidence for the tier
        confidence = self.tier_confidence[source.tier]
        
        # Adjust for source-specific confidence
        confidence *= source.confidence_base
        
        # Adjust for data freshness
        if data_age_hours is not None:
            freshness_factor = self._calculate_freshness_factor(data_age_hours)
            confidence *= freshness_factor
        
        # Adjust for response time (slower responses may indicate issues)
        response_time_factor = self._calculate_response_time_factor(execution_time_ms)
        confidence *= response_time_factor
        
        # Adjust for data completeness
        completeness_factor = self._calculate_completeness_factor(data)
        confidence *= completeness_factor
        
        return max(0.0, min(1.0, confidence))
    
    def calculate_estimation_confidence(
        self,
        data_type: str,
        request_params: Dict[str, Any],
        available_context: Optional[Dict[str, Any]] = None
    ) -> float:
        """Calculate confidence for estimated/calculated data."""
        
        base_confidence = 0.4  # Start with low confidence for estimates
        
        # Adjust based on data type
        type_factors = {
            "keyword_difficulty": 0.6,    # Can be reasonably estimated
            "domain_authority": 0.5,      # Moderate estimation accuracy
            "backlink_count": 0.3,        # Hard to estimate accurately
            "serp_position": 0.4,         # Depends on many factors
            "search_volume": 0.3          # Highly variable
        }
        
        base_confidence *= type_factors.get(data_type, 0.4)
        
        # Adjust based on available context
        if available_context:
            context_factor = self._calculate_context_factor(available_context)
            base_confidence *= context_factor
        
        return max(0.2, min(0.7, base_confidence))  # Cap estimation confidence
    
    def calculate_mixed_confidence(
        self,
        component_confidences: Dict[str, float],
        component_weights: Dict[str, float]
    ) -> float:
        """Calculate overall confidence from multiple components."""
        
        if not component_confidences or not component_weights:
            return 0.0
        
        weighted_sum = 0.0
        total_weight = 0.0
        
        for component, confidence in component_confidences.items():
            weight = component_weights.get(component, 0.0)
            weighted_sum += confidence * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
        
        return weighted_sum / total_weight
    
    def get_confidence_level(self, confidence: float) -> DataQuality:
        """Convert numeric confidence to quality level."""
        if confidence >= 0.90:
            return DataQuality.EXCELLENT
        elif confidence >= 0.75:
            return DataQuality.GOOD
        elif confidence >= 0.60:
            return DataQuality.FAIR
        elif confidence >= 0.40:
            return DataQuality.POOR
        else:
            return DataQuality.VERY_POOR
    
    def get_user_message(self, confidence: float, sources_used: list[str]) -> str:
        """Generate user-friendly message about data confidence."""
        
        quality = self.get_confidence_level(confidence)
        
        messages = {
            DataQuality.EXCELLENT: "✅ Complete analysis with real-time data",
            DataQuality.GOOD: "✅ High-quality analysis with recent data",
            DataQuality.FAIR: "⚠️ Good analysis with some estimated metrics",
            DataQuality.POOR: "⚠️ Partial analysis - some data sources unavailable",
            DataQuality.VERY_POOR: "🔄 Limited analysis using estimated data only"
        }
        
        base_message = messages[quality]
        
        # Add source information for transparency
        if "estimation" in sources_used:
            base_message += " (includes estimated metrics)"
        elif "cache" in sources_used:
            base_message += " (includes cached data)"
        
        return base_message
    
    def _calculate_freshness_factor(self, age_hours: float) -> float:
        """Calculate confidence factor based on data age."""
        
        if age_hours < 1:
            return self.freshness_decay["immediate"]
        elif age_hours < 24:
            return self.freshness_decay["recent"]
        elif age_hours < 168:  # 7 days
            return self.freshness_decay["daily"]
        elif age_hours < 720:  # 30 days
            return self.freshness_decay["weekly"]
        elif age_hours < 2160:  # 90 days
            return self.freshness_decay["monthly"]
        else:
            return self.freshness_decay["stale"]
    
    def _calculate_response_time_factor(self, execution_time_ms: float) -> float:
        """Calculate confidence factor based on API response time."""
        
        # Faster responses generally indicate healthier APIs
        if execution_time_ms < 1000:  # < 1 second
            return 1.0
        elif execution_time_ms < 5000:  # < 5 seconds
            return 0.95
        elif execution_time_ms < 10000:  # < 10 seconds
            return 0.90
        elif execution_time_ms < 30000:  # < 30 seconds
            return 0.80
        else:
            return 0.70  # Very slow response
    
    def _calculate_completeness_factor(self, data: Any) -> float:
        """Calculate confidence factor based on data completeness."""
        
        if not data:
            return 0.0
        
        # For dict data, check for missing/null values
        if isinstance(data, dict):
            total_fields = len(data)
            if total_fields == 0:
                return 0.0
            
            complete_fields = sum(1 for value in data.values() if value is not None and value != "")
            completeness_ratio = complete_fields / total_fields
            
            # Apply sigmoid-like curve for completeness scoring
            if completeness_ratio >= 0.9:
                return 1.0
            elif completeness_ratio >= 0.7:
                return 0.95
            elif completeness_ratio >= 0.5:
                return 0.85
            else:
                return 0.70
        
        # For list data, check if it's populated
        elif isinstance(data, list):
            return 1.0 if len(data) > 0 else 0.5
        
        # For other data types, assume complete if present
        return 1.0
    
    def _calculate_context_factor(self, context: Dict[str, Any]) -> float:
        """Calculate confidence boost from available context data."""
        
        context_factor = 1.0
        
        # Boost confidence if we have related data
        if context.get("domain_age"):
            context_factor *= 1.1
        
        if context.get("content_analysis"):
            context_factor *= 1.15
        
        if context.get("technical_seo_score"):
            context_factor *= 1.1
        
        if context.get("historical_data"):
            context_factor *= 1.2
        
        if context.get("competitor_data"):
            context_factor *= 1.1
        
        return min(1.5, context_factor)  # Cap the boost
    
    def create_confidence_report(
        self,
        overall_confidence: float,
        component_confidences: Dict[str, float],
        sources_used: list[str],
        missing_data: list[str] = None
    ) -> Dict[str, Any]:
        """Create a comprehensive confidence report."""
        
        quality_level = self.get_confidence_level(overall_confidence)
        user_message = self.get_user_message(overall_confidence, sources_used)
        
        return {
            "overall_confidence": overall_confidence,
            "confidence_percentage": int(overall_confidence * 100),
            "quality_level": quality_level.value,
            "user_message": user_message,
            "component_confidences": component_confidences,
            "sources_used": sources_used,
            "missing_data": missing_data or [],
            "recommendations": self._generate_recommendations(overall_confidence, missing_data or []),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def _generate_recommendations(self, confidence: float, missing_data: list[str]) -> list[str]:
        """Generate recommendations based on confidence level."""
        
        recommendations = []
        
        if confidence < 0.6:
            recommendations.append("Consider retrying the analysis in a few minutes when APIs may be available")
        
        if missing_data:
            if "backlinks" in missing_data:
                recommendations.append("Connect Google Search Console for more accurate domain authority data")
            if "keywords" in missing_data:
                recommendations.append("Consider manual keyword research to supplement automated analysis")
        
        if confidence < 0.4:
            recommendations.append("Results are heavily estimated - use for general guidance only")
        
        return recommendations




