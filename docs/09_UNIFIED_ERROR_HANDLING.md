# 09. Unified Error Handling

## Overview

This document defines the standardized error handling strategy across the Martech Engine platform, ensuring consistent, traceable, and user-friendly error responses throughout the system. The approach covers backend API error handling, frontend client-side error management, monitoring, and alerting.

## Error Response Schema

All API errors follow a standardized JSON response format:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": {},
    "trace_id": "string",
    "retry_after": "integer (optional)",
    "timestamp": "ISO8601 datetime"
  }
}
```

### Schema Components

- **code**: Standardized error code (e.g., `AUTH_INVALID_CREDENTIALS`, `CREDIT_INSUFFICIENT_FUNDS`)
- **message**: Human-readable error description
- **details**: Additional context or structured data about the error
- **trace_id**: Unique identifier for tracing requests across services
- **retry_after**: Seconds to wait before retrying (for rate limiting/transient errors)
- **timestamp**: When the error occurred

## Error Categories

### 1. Authentication Errors (401, 403)

- `AUTH_INVALID_CREDENTIALS`: Invalid username/password
- `AUTH_TOKEN_EXPIRED`: JWT token has expired
- `AUTH_TOKEN_INVALID`: Malformed or invalid JWT token
- `AUTH_FORBIDDEN`: User lacks required permissions
- `AUTH_ACCOUNT_LOCKED`: Account temporarily locked due to failed attempts

### 2. Validation Errors (400)

- `VALIDATION_INVALID_INPUT`: Request data fails validation
- `VALIDATION_MISSING_FIELD`: Required field not provided
- `VALIDATION_INVALID_FORMAT`: Field value has incorrect format

### 3. Business Logic Errors (400, 409)

- `BUSINESS_CREDIT_INSUFFICIENT`: Not enough credits for operation
- `BUSINESS_PROJECT_LIMIT_REACHED`: Maximum projects limit reached
- `BUSINESS_DUPLICATE_RESOURCE`: Resource already exists
- `BUSINESS_CONFLICT`: Operation conflicts with current state

### 4. External Service Errors (502, 503)

- `EXTERNAL_SERVICE_TIMEOUT`: Third-party API timeout
- `EXTERNAL_SERVICE_ERROR`: Third-party API returned error
- `EXTERNAL_SERVICE_UNAVAILABLE`: Third-party service unavailable

### 5. System Errors (500, 503)

- `SYSTEM_INTERNAL_ERROR`: Unexpected server error
- `SYSTEM_DATABASE_ERROR`: Database operation failed
- `SYSTEM_SERVICE_UNAVAILABLE`: Core service unavailable

## Backend Implementation

### FastAPI Exception Handlers

```python
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import uuid
from datetime import datetime

app = FastAPI()

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    trace_id = str(uuid.uuid4())
    
    # Log error with trace ID for debugging
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}", 
                 extra={"trace_id": trace_id, "url": str(request.url)})
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": get_error_code(exc.status_code),
                "message": exc.detail,
                "details": getattr(exc, 'details', {}),
                "trace_id": trace_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    trace_id = str(uuid.uuid4())
    
    # Log unexpected errors
    logger.error(f"Unexpected error: {str(exc)}", 
                 extra={"trace_id": trace_id, "url": str(request.url)}, 
                 exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "SYSTEM_INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": {},
                "trace_id": trace_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )
```

### Custom Exception Classes

```python
from fastapi import HTTPException

class CreditInsufficientError(HTTPException):
    def __init__(self, required_credits: int, available_credits: int):
        super().__init__(
            status_code=400,
            detail="Insufficient credits for this operation",
            headers={"Retry-After": "3600"}  # 1 hour suggestion
        )
        self.details = {
            "required": required_credits,
            "available": available_credits
        }

class RateLimitExceededError(HTTPException):
    def __init__(self, retry_after: int = 60):
        super().__init__(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)}
        )
        self.details = {
            "retry_after": retry_after
        }
```

### Middleware for Trace ID Propagation

```python
from starlette.middleware.base import BaseHTTPMiddleware
import uuid

class TraceIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Extract or generate trace ID
        trace_id = request.headers.get('X-Trace-ID') or str(uuid.uuid4())
        
        # Add to request state for use in handlers
        request.state.trace_id = trace_id
        
        # Process request
        response = await call_next(request)
        
        # Add trace ID to response headers
        response.headers['X-Trace-ID'] = trace_id
        
        return response
```

## Retry Logic and Circuit Breaker

### Exponential Backoff Strategy

```python
import asyncio
import random
from typing import Callable, Any

async def exponential_backoff(
    operation: Callable,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0
) -> Any:
    """Execute operation with exponential backoff retry logic"""
    for attempt in range(max_retries + 1):
        try:
            return await operation()
        except (RateLimitExceededError, ExternalServiceError) as e:
            if attempt == max_retries:
                raise e
            
            # Calculate delay with jitter
            delay = min(base_delay * (2 ** attempt), max_delay)
            jitter = random.uniform(0, delay * 0.1)
            await asyncio.sleep(delay + jitter)
```

### Circuit Breaker Pattern

```python
from enum import Enum
import time

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
    
    def call(self, func, *args, **kwargs):
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.timeout:
                self.state = CircuitState.HALF_OPEN
            else:
                raise ExternalServiceError("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e
    
    def on_success(self):
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
```

## Client-Side Error Handling (TypeScript)

### Error Response Interface

```typescript
interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details: Record<string, any>;
    trace_id: string;
    retry_after?: number;
    timestamp: string;
  };
}

interface APIError extends Error {
  code: string;
  traceId: string;
  retryAfter?: number;
  details?: Record<string, any>;
}
```

### Error Handling Service

```typescript
class ErrorHandlingService {
  private static instance: ErrorHandlingService;
  
  private constructor() {}
  
  public static getInstance(): ErrorHandlingService {
    if (!ErrorHandlingService.instance) {
      ErrorHandlingService.instance = new ErrorHandlingService();
    }
    return ErrorHandlingService.instance;
  }
  
  public async handleAPIError(response: Response): Promise<APIError> {
    const errorData: ErrorResponse = await response.json();
    
    const error = new Error(errorData.error.message) as APIError;
    error.code = errorData.error.code;
    error.traceId = errorData.error.trace_id;
    error.retryAfter = errorData.error.retry_after;
    error.details = errorData.error.details;
    
    // Log error for debugging
    console.error(`API Error [${error.traceId}]: ${error.code} - ${error.message}`);
    
    return error;
  }
  
  public shouldRetry(error: APIError): boolean {
    return [
      'EXTERNAL_SERVICE_TIMEOUT',
      'EXTERNAL_SERVICE_UNAVAILABLE',
      'SYSTEM_SERVICE_UNAVAILABLE'
    ].includes(error.code);
  }
  
  public getRetryDelay(attempt: number): number {
    // Exponential backoff with jitter
    const baseDelay = 1000; // 1 second
    const maxDelay = 60000; // 1 minute
    const delay = Math.min(baseDelay * Math.pow(2, attempt), maxDelay);
    const jitter = Math.random() * delay * 0.1;
    return delay + jitter;
  }
}
```

### Retry Logic with Circuit Breaker

```typescript
async function apiCallWithRetry<T>(
  apiCall: () => Promise<T>,
  maxRetries: number = 3
): Promise<T> {
  const errorService = ErrorHandlingService.getInstance();
  const circuitBreaker = new CircuitBreaker();
  
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return circuitBreaker.call(apiCall);
    } catch (error) {
      if (attempt === maxRetries || !errorService.shouldRetry(error)) {
        throw error;
      }
      
      // Wait before retry
      const delay = errorService.getRetryDelay(attempt);
      if (error.retryAfter) {
        // Use server-suggested retry time if available
        await new Promise(resolve => setTimeout(resolve, error.retryAfter * 1000));
      } else {
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
  }
  
  throw new Error("Max retries exceeded");
}
```

## Monitoring and Alerting

### Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# Error metrics
error_total = Counter(
    'app_errors_total',
    'Total number of errors',
    ['error_type', 'endpoint', 'service']
)

error_duration = Histogram(
    'app_error_duration_seconds',
    'Error handling duration',
    ['error_type']
)

# Service health
circuit_breaker_state = Gauge(
    'app_circuit_breaker_state',
    'Current state of circuit breaker (0=closed, 1=open, 2=half_open)',
    ['service']
)

# Record errors
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    # ... existing error handling ...
    
    # Record metric
    error_total.labels(
        error_type=get_error_type(exc),
        endpoint=str(request.url),
        service="backend"
    ).inc()
    
    return response
```

### Alerting Rules

```yaml
# Alert when error rate exceeds threshold
- alert: HighErrorRate
  expr: rate(app_errors_total[5m]) > 0.05
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High error rate ({{ $value }})"
    description: "Error rate above 5% for more than 2 minutes"

# Alert on specific critical errors
- alert: CriticalErrors
  expr: sum(rate(app_errors_total{error_type=~"SYSTEM_INTERNAL_ERROR|DATABASE_ERROR"}[5m])) > 0
  for: 1m
  labels:
    severity: critical
  annotations:
    summary: "Critical system errors detected"
    description: "Critical errors requiring immediate attention"

# Alert on circuit breaker open state
- alert: CircuitBreakerOpen
  expr: app_circuit_breaker_state == 1
  for: 30s
  labels:
    severity: critical
  annotations:
    summary: "Circuit breaker is OPEN"
    description: "External service circuit breaker is open, service degraded"
```

## Security Considerations

### PII and Sensitive Data Protection

1. **No PII in Error Messages**: Never include user data, passwords, or sensitive information in error responses
2. **Generic Messages for Security Errors**: Use generic messages for authentication failures to prevent enumeration
3. **Log Sanitization**: Sanitize logs to remove sensitive data before storage
4. **Trace ID Propagation**: Use trace IDs for debugging without exposing sensitive data

### Example Implementation

```python
def sanitize_error_message(message: str, sensitive_data: List[str]) -> str:
    """Remove sensitive data from error messages"""
    sanitized = message
    for data in sensitive_data:
        sanitized = sanitized.replace(data, "[REDACTED]")
    return sanitized

@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    trace_id = str(uuid.uuid4())
    
    # Log detailed error server-side (with trace ID)
    logger.error(f"Validation error: {exc.errors()}", 
                 extra={"trace_id": trace_id})
    
    # Return generic message to client
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "VALIDATION_INVALID_INPUT",
                "message": "Invalid input data provided",
                "details": {},  # No sensitive details
                "trace_id": trace_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )
```

## SSE and Webhook Error Handling

### Error Event Emission

```python
async def emit_error_event(scan_id: str, error: Exception, trace_id: str):
    """Emit error event via SSE with privacy considerations"""
    error_event = {
        "event": "ERROR",
        "data": {
            "scan_id": scan_id,
            "error_code": get_error_code(error),
            "message": get_generic_error_message(error),  # No sensitive details
            "trace_id": trace_id,
            "timestamp": datetime.utcnow().isoformat()
        }
    }
    
    await sse_service.emit_event(scan_id, error_event)
```

### Webhook Error Handling

```python
class WebhookService:
    def __init__(self):
        self.circuit_breaker = CircuitBreaker()
    
    async def send_webhook(self, url: str, payload: dict):
        try:
            response = await self.circuit_breaker.call(
                httpx.post, 
                url, 
                json=payload,
                timeout=30.0
            )
            response.raise_for_status()
        except Exception as e:
            # Log error with trace ID
            trace_id = str(uuid.uuid4())
            logger.error(f"Webhook delivery failed: {str(e)}", 
                        extra={"trace_id": trace_id, "webhook_url": url})
            
            # Record metric
            webhook_errors_total.inc()
            
            # Retry logic for transient errors
            if self.should_retry(e):
                await self.schedule_retry(url, payload, trace_id)
            
            raise WebhookDeliveryError(f"Failed to deliver webhook: {str(e)}")
```

## Protocol and Status Code Mapping

| Error Category | HTTP Status | Error Code Pattern | Retry Behavior |
|----------------|-------------|-------------------|----------------|
| Authentication | 401, 403 | AUTH_* | No |
| Validation | 400 | VALIDATION_* | No |
| Business Logic | 400, 409 | BUSINESS_* | Conditional |
| Rate Limiting | 429 | RATE_LIMIT_* | Yes (with Retry-After) |
| External Service | 502, 503 | EXTERNAL_SERVICE_* | Yes |
| System Errors | 500, 503 | SYSTEM_* | Yes (with backoff) |

## Acceptance Criteria

### Error Handling Implementation

- [ ] All API endpoints return standardized error responses
- [ ] Trace IDs are generated and propagated for all requests
- [ ] Error codes follow consistent naming conventions
- [ ] Retry-after headers are set for rate limiting errors
- [ ] Sensitive data is not exposed in error messages

### Client-Side Implementation

- [ ] Frontend handles all error types appropriately
- [ ] Retry logic implemented for transient errors
- [ ] User-friendly error messages displayed
- [ ] Error details logged with trace IDs

### Monitoring and Alerting

- [ ] Error metrics collected and exposed via Prometheus
- [ ] Alerting rules configured for critical errors
- [ ] Dashboard created for error monitoring
- [ ] Circuit breaker state monitored

## Related Documentation

- `06_ORCHESTRATOR_STATE_MACHINE.md` - Error handling in scan orchestration
- `18_SYSTEM_INTEGRATIONS.md` - External service error handling
- `ARCHITECTURE_IMPROVEMENTS_SUMMARY.md` - Security and privacy enhancements
