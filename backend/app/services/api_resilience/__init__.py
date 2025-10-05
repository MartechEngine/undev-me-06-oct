"""
API Resilience Module
Provides fallback mechanisms and circuit breaker patterns for external API dependencies.
"""

from .circuit_breaker import APICircuitBreaker
from .fallback_manager import FallbackManager
from .data_estimator import DataEstimator
from .confidence_scorer import ConfidenceScorer

__all__ = [
    "APICircuitBreaker",
    "FallbackManager", 
    "DataEstimator",
    "ConfidenceScorer"
]




