"""
Fallback Manager
Coordinates fallback strategies across different data sources and APIs.
"""
import asyncio
from typing import Dict, Any, Optional, List, Callable, Union
from datetime import datetime, timedelta
from enum import Enum
import json

from app.core.config import settings
from app.core.logging import get_logger
from app.services.api_resilience.circuit_breaker import circuit_breaker_manager, CircuitBreakerOpenError
from app.services.api_resilience.confidence_scorer import ConfidenceScorer
from app.services.api_resilience.data_estimator import DataEstimator
from app.services.api_resilience.types import DataSource, FallbackTier

logger = get_logger(__name__)


 


class FallbackResult:
    """Result from fallback execution with metadata."""
    
    def __init__(
        self,
        data: Any,
        source: str,
        tier: FallbackTier,
        confidence: float,
        execution_time_ms: int,
        from_cache: bool = False,
        estimated: bool = False
    ):
        self.data = data
        self.source = source
        self.tier = tier
        self.confidence = confidence
        self.execution_time_ms = execution_time_ms
        self.from_cache = from_cache
        self.estimated = estimated
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "data": self.data,
            "source": self.source,
            "tier": self.tier.value,
            "confidence": self.confidence,
            "execution_time_ms": self.execution_time_ms,
            "from_cache": self.from_cache,
            "estimated": self.estimated,
            "timestamp": self.timestamp.isoformat()
        }


class FallbackManager:
    """Manages fallback strategies for different data types."""
    
    def __init__(self):
        self.data_sources: Dict[str, List[DataSource]] = {}
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.confidence_scorer = ConfidenceScorer()
        self.data_estimator = DataEstimator()
        logger.info("Fallback manager initialized")
    
    def register_data_source(
        self,
        data_type: str,
        source: DataSource
    ):
        """Register a data source for a specific data type."""
        if data_type not in self.data_sources:
            self.data_sources[data_type] = []
        
        self.data_sources[data_type].append(source)
        # Sort by tier priority (primary first)
        self.data_sources[data_type].sort(key=lambda x: list(FallbackTier).index(x.tier))
        
        logger.info(f"Registered {source.name} as {source.tier.value} source for {data_type}")
    
    async def get_data(
        self,
        data_type: str,
        request_params: Dict[str, Any],
        cache_key: Optional[str] = None,
        force_refresh: bool = False
    ) -> FallbackResult:
        """Get data using fallback strategy."""
        
        # Generate cache key if not provided
        if not cache_key:
            cache_key = self._generate_cache_key(data_type, request_params)
        
        # Check cache first (unless force refresh)
        if not force_refresh:
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                return cached_result
        
        # Get available data sources
        sources = self.data_sources.get(data_type, [])
        if not sources:
            raise ValueError(f"No data sources registered for {data_type}")
        
        # Try each source in order
        last_error = None
        for source in sources:
            try:
                result = await self._try_source(source, request_params, cache_key)
                if result:
                    # Cache successful result
                    self._cache_result(cache_key, result, source.cache_ttl_seconds)
                    return result
                    
            except CircuitBreakerOpenError:
                logger.warning(f"Circuit breaker open for {source.name}, trying next source")
                continue
            except Exception as e:
                logger.warning(f"Source {source.name} failed: {str(e)}")
                last_error = e
                continue
        
        # All sources failed, try estimation as last resort
        try:
            estimated_data = await self.data_estimator.estimate_data(data_type, request_params)
            confidence = self.confidence_scorer.calculate_estimation_confidence(data_type, request_params)
            
            result = FallbackResult(
                data=estimated_data,
                source="estimation",
                tier=FallbackTier.QUATERNARY,
                confidence=confidence,
                execution_time_ms=0,
                estimated=True
            )
            
            logger.info(f"Using estimated data for {data_type} with confidence {confidence:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"Estimation failed for {data_type}: {str(e)}")
            raise Exception(f"All fallback sources failed for {data_type}. Last error: {last_error}")
    
    async def _try_source(
        self,
        source: DataSource,
        request_params: Dict[str, Any],
        cache_key: str
    ) -> Optional[FallbackResult]:
        """Try to get data from a specific source."""
        
        # Get circuit breaker for this source
        breaker = circuit_breaker_manager.get_breaker(source.name)
        
        start_time = datetime.utcnow()
        
        try:
            # Execute with circuit breaker protection
            data = await breaker.call(source.handler, **request_params)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Calculate confidence based on source and data quality
            confidence = self.confidence_scorer.calculate_source_confidence(
                source, data, execution_time
            )
            
            return FallbackResult(
                data=data,
                source=source.name,
                tier=source.tier,
                confidence=confidence,
                execution_time_ms=int(execution_time)
            )
            
        except asyncio.TimeoutError:
            logger.warning(f"Timeout for source {source.name}")
            raise
        except Exception as e:
            logger.error(f"Error from source {source.name}: {str(e)}")
            raise
    
    def _generate_cache_key(self, data_type: str, params: Dict[str, Any]) -> str:
        """Generate a cache key from data type and parameters."""
        # Sort params for consistent key generation
        sorted_params = json.dumps(params, sort_keys=True)
        return f"{data_type}:{hash(sorted_params)}"
    
    def _get_from_cache(self, cache_key: str) -> Optional[FallbackResult]:
        """Get result from cache if still valid."""
        if cache_key not in self.cache:
            return None
        
        cached_entry = self.cache[cache_key]
        
        # Check if cache entry is still valid
        cache_time = datetime.fromisoformat(cached_entry["timestamp"])
        ttl_seconds = cached_entry.get("ttl_seconds", 3600)
        
        if (datetime.utcnow() - cache_time).total_seconds() > ttl_seconds:
            # Cache expired
            del self.cache[cache_key]
            return None
        
        # Return cached result
        result_data = cached_entry["result"]
        result = FallbackResult(
            data=result_data["data"],
            source=result_data["source"],
            tier=FallbackTier(result_data["tier"]),
            confidence=result_data["confidence"],
            execution_time_ms=result_data["execution_time_ms"],
            from_cache=True,
            estimated=result_data.get("estimated", False)
        )
        
        logger.debug(f"Cache hit for {cache_key}")
        return result
    
    def _cache_result(self, cache_key: str, result: FallbackResult, ttl_seconds: int):
        """Cache a successful result."""
        self.cache[cache_key] = {
            "result": result.to_dict(),
            "timestamp": datetime.utcnow().isoformat(),
            "ttl_seconds": ttl_seconds
        }
        
        logger.debug(f"Cached result for {cache_key} with TTL {ttl_seconds}s")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_entries = len(self.cache)
        expired_entries = 0
        
        current_time = datetime.utcnow()
        for entry in self.cache.values():
            cache_time = datetime.fromisoformat(entry["timestamp"])
            ttl_seconds = entry.get("ttl_seconds", 3600)
            
            if (current_time - cache_time).total_seconds() > ttl_seconds:
                expired_entries += 1
        
        return {
            "total_entries": total_entries,
            "active_entries": total_entries - expired_entries,
            "expired_entries": expired_entries,
            "registered_data_types": list(self.data_sources.keys()),
            "circuit_breaker_stats": circuit_breaker_manager.get_all_stats()
        }
    
    def clear_cache(self, data_type: Optional[str] = None):
        """Clear cache entries."""
        if data_type:
            # Clear cache for specific data type
            keys_to_remove = [key for key in self.cache.keys() if key.startswith(f"{data_type}:")]
            for key in keys_to_remove:
                del self.cache[key]
            logger.info(f"Cleared cache for {data_type}")
        else:
            # Clear all cache
            self.cache.clear()
            logger.info("Cleared all cache entries")
    
    def get_available_sources(self, data_type: str) -> List[Dict[str, Any]]:
        """Get available sources for a data type with their health status."""
        sources = self.data_sources.get(data_type, [])
        healthy_apis = circuit_breaker_manager.get_healthy_apis()
        
        return [
            {
                "name": source.name,
                "tier": source.tier.value,
                "healthy": source.name in healthy_apis,
                "cost_factor": source.cost_factor,
                "confidence_base": source.confidence_base
            }
            for source in sources
        ]


# Global fallback manager instance
fallback_manager = FallbackManager()




