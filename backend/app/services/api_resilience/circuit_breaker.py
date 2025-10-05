"""
Circuit Breaker Pattern Implementation
Prevents cascading failures by monitoring API health and automatically failing fast.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Callable
from enum import Enum
import logging

from app.core.logging import get_logger

logger = get_logger(__name__)


class CircuitState(Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing fast
    HALF_OPEN = "half_open"  # Testing recovery


class APICircuitBreaker:
    """Circuit breaker for external API calls with health monitoring."""
    
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        timeout_seconds: int = 300,  # 5 minutes
        success_threshold: int = 3,
        health_check_interval: int = 60
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.success_threshold = success_threshold
        self.health_check_interval = health_check_interval
        
        # State tracking
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.last_success_time: Optional[datetime] = None
        
        # Metrics
        self.total_requests = 0
        self.total_failures = 0
        self.total_successes = 0
        
        logger.info(f"Circuit breaker '{name}' initialized with threshold {failure_threshold}")
    
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        self.total_requests += 1
        
        # Check if circuit is open
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                self.success_count = 0
                logger.info(f"Circuit breaker '{self.name}' transitioning to HALF_OPEN")
            else:
                raise CircuitBreakerOpenError(f"Circuit breaker '{self.name}' is OPEN")
        
        try:
            # Execute the function
            result = await func(*args, **kwargs) if asyncio.iscoroutinefunction(func) else func(*args, **kwargs)
            
            # Record success
            self._record_success()
            return result
            
        except Exception as e:
            # Record failure
            self._record_failure()
            raise e
    
    def _record_success(self):
        """Record a successful API call."""
        self.total_successes += 1
        self.last_success_time = datetime.utcnow()
        
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._reset_circuit()
        elif self.state == CircuitState.CLOSED:
            # Reset failure count on success
            self.failure_count = 0
    
    def _record_failure(self):
        """Record a failed API call."""
        self.total_failures += 1
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self._open_circuit()
    
    def _open_circuit(self):
        """Open the circuit breaker."""
        self.state = CircuitState.OPEN
        logger.warning(f"Circuit breaker '{self.name}' OPENED after {self.failure_count} failures")
    
    def _reset_circuit(self):
        """Reset circuit breaker to closed state."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        logger.info(f"Circuit breaker '{self.name}' CLOSED - service recovered")
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        if not self.last_failure_time:
            return True
        
        time_since_failure = datetime.utcnow() - self.last_failure_time
        return time_since_failure.total_seconds() >= self.timeout_seconds
    
    def get_stats(self) -> Dict[str, Any]:
        """Get circuit breaker statistics."""
        failure_rate = (self.total_failures / self.total_requests) if self.total_requests > 0 else 0
        
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "total_requests": self.total_requests,
            "total_failures": self.total_failures,
            "total_successes": self.total_successes,
            "failure_rate": failure_rate,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "last_success_time": self.last_success_time.isoformat() if self.last_success_time else None
        }
    
    def force_open(self):
        """Manually open the circuit breaker."""
        self.state = CircuitState.OPEN
        self.last_failure_time = datetime.utcnow()
        logger.warning(f"Circuit breaker '{self.name}' manually OPENED")
    
    def force_close(self):
        """Manually close the circuit breaker."""
        self._reset_circuit()
        logger.info(f"Circuit breaker '{self.name}' manually CLOSED")


class CircuitBreakerOpenError(Exception):
    """Raised when circuit breaker is open and blocking requests."""
    pass


class CircuitBreakerManager:
    """Manages multiple circuit breakers for different APIs."""
    
    def __init__(self):
        self.breakers: Dict[str, APICircuitBreaker] = {}
        logger.info("Circuit breaker manager initialized")
    
    def get_breaker(
        self,
        name: str,
        failure_threshold: int = 5,
        timeout_seconds: int = 300,
        success_threshold: int = 3
    ) -> APICircuitBreaker:
        """Get or create a circuit breaker for an API."""
        if name not in self.breakers:
            self.breakers[name] = APICircuitBreaker(
                name=name,
                failure_threshold=failure_threshold,
                timeout_seconds=timeout_seconds,
                success_threshold=success_threshold
            )
        return self.breakers[name]
    
    def get_all_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all circuit breakers."""
        return {name: breaker.get_stats() for name, breaker in self.breakers.items()}
    
    def get_healthy_apis(self) -> list[str]:
        """Get list of APIs with closed circuit breakers."""
        return [
            name for name, breaker in self.breakers.items()
            if breaker.state == CircuitState.CLOSED
        ]
    
    def get_unhealthy_apis(self) -> list[str]:
        """Get list of APIs with open circuit breakers."""
        return [
            name for name, breaker in self.breakers.items()
            if breaker.state == CircuitState.OPEN
        ]


# Global circuit breaker manager instance
circuit_breaker_manager = CircuitBreakerManager()




