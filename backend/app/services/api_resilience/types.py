"""
Shared types for API resilience components to avoid circular imports.
"""
from typing import Callable
from dataclasses import dataclass
from enum import Enum


class FallbackTier(Enum):
    PRIMARY = "primary"
    SECONDARY = "secondary"
    TERTIARY = "tertiary"
    QUATERNARY = "quaternary"


@dataclass
class DataSource:
    """Represents a data source with its configuration."""
    name: str
    tier: FallbackTier
    handler: Callable
    cost_factor: float = 1.0
    confidence_base: float = 0.9
    timeout_seconds: int = 30
    cache_ttl_seconds: int = 3600
