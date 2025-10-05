# 19. Unified Monitoring and Observability

## Overview

This document defines the comprehensive monitoring and observability strategy for the Martech Engine platform, ensuring real-time visibility into system performance, user experience, and operational health. The approach integrates metrics collection, structured logging, alerting, and incident management to provide actionable insights for maintaining system reliability and performance.

## Monitoring Components

### 1. Metrics Collection

#### Prometheus Metrics

The system exposes metrics via Prometheus endpoints for collection and analysis:

```python
from prometheus_client import Counter, Histogram, Gauge, Summary

# Traffic and Health Metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code']
)

request_latency_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

error_rate_ratio = Gauge(
    'http_error_rate',
    'Current HTTP error rate ratio'
)

# Credit and Cost Metrics
provider_cost_credits_total = Counter(
    'provider_cost_credits_total',
    'Total credits consumed by service',
    ['service', 'operation']
)

budget_reserve_total = Counter(
    'budget_reserve_total',
    'Total credit reservations',
    ['project_id']
)

budget_refund_total = Counter(
    'budget_refund_total',
    'Total credit refunds',
    ['project_id']
)

# SSE Metrics
sse_events_total = Counter(
    'sse_events_total',
    'Total SSE events emitted',
    ['event_type']
)

sse_disconnects_total = Counter(
    'sse_disconnects_total',
    'Total SSE client disconnects',
    ['environment']
)

# Infrastructure Metrics
cpu_usage_ratio = Gauge(
    'cpu_usage_ratio',
    'Current CPU usage ratio'
)

memory_usage_ratio = Gauge(
    'memory_usage_ratio',
    'Current memory usage ratio'
)

queue_depth_gauge = Gauge(
    'queue_depth',
    'Current task queue depth',
    ['worker_type']
)
```

#### Custom Metrics Collection

```python
class MetricsCollector:
    def __init__(self):
        self.prometheus_client = PrometheusClient()
    
    def collect_api_metrics(self, request, response, duration):
        """Collect API performance metrics"""
        http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code
        ).inc()
        
        request_latency_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)
    
    def collect_credit_metrics(self, service, operation, credits_used):
        """Collect credit consumption metrics"""
        provider_cost_credits_total.labels(
            service=service,
            operation=operation
        ).inc(credits_used)
    
    def collect_sse_metrics(self, event_type):
        """Collect SSE event metrics"""
        sse_events_total.labels(event_type=event_type).inc()
```

### 2. Structured Logging

#### Log Format Standard

All application logs follow a structured JSON format with consistent fields:

```json
{
  "timestamp": "2023-10-27T10:00:00.123Z",
  "level": "INFO",
  "service": "backend",
  "component": "credit_service",
  "trace_id": "a1b2c3d4-e5f6-7890-g1h2-i3j4k5l6m7n8",
  "span_id": "n8m7l6k5-j4i3-h2g1-0987-654321fedcba",
  "message": "Credit reservation successful",
  "fields": {
    "user_id": 12345,
    "project_id": 67890,
    "credits_reserved": 100,
    "operation": "scan_initiation"
  }
}
```

#### PII Redaction

```python
import logging
import re
from typing import Dict, Any

class PIIRedactingFormatter(logging.Formatter):
    PII_PATTERNS = [
        (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), '[EMAIL_REDACTED]'),
        (re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), '[SSN_REDACTED]'),
        (re.compile(r'\b(?:\d{4}[ -]?){3}\d{4}\b'), '[CARD_REDACTED]'),
    ]
    
    def format(self, record):
        # Format the log record
        log_message = super().format(record)
        
        # Redact PII from the message
        for pattern, replacement in self.PII_PATTERNS:
            log_message = pattern.sub(replacement, log_message)
        
        return log_message

# Logger setup
logger = logging.getLogger('martech_engine')
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
formatter = PIIRedactingFormatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)
```

### 3. Health Checks

#### System Health Endpoints

```python
from fastapi import APIRouter, Depends
from typing import Dict

router = APIRouter()

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "martech-engine-backend"
    }

@router.get("/health/detailed")
async def detailed_health_check(
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Detailed health check with dependency verification"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {}
    }
    
    # Database health
    try:
        db.execute("SELECT 1")
        health_status["checks"]["database"] = {"status": "healthy"}
    except Exception as e:
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    # Redis health
    try:
        redis_client.ping()
        health_status["checks"]["redis"] = {"status": "healthy"}
    except Exception as e:
        health_status["checks"]["redis"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health_status["status"] = "degraded"
    
    return health_status
```

## Alerting System

### Alert Types and Thresholds

#### Performance Alerts

```yaml
# High error rate alert
- alert: HighErrorRate
  expr: rate(http_requests_total{status_code=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High error rate detected"
    description: "Error rate of {{ $value }}% exceeds threshold of 5%"

# High latency alert
- alert: HighLatency
  expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
  for: 1m
  labels:
    severity: warning
  annotations:
    summary: "High API latency detected"
    description: "95th percentile latency of {{ $value }}s exceeds threshold of 2s"
```

#### Business Alerts

```yaml
# Low credit balance alert
- alert: LowCreditBalance
  expr: budget_current_balance < 100
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "Low credit balance"
    description: "Credit balance of {{ $value }} is below threshold of 100 credits"

# Budget exhaustion alert
- alert: BudgetExhausted
  expr: rate(budget_reserve_total[1h]) > 0 and budget_current_balance == 0
  for: 1m
  labels:
    severity: critical
  annotations:
    summary: "Project budget exhausted"
    description: "Project has zero credits remaining but requests are still being made"
```

#### Infrastructure Alerts

```yaml
# High CPU usage
- alert: HighCPUUsage
  expr: cpu_usage_ratio > 0.85
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High CPU usage"
    description: "CPU usage of {{ $value }}% exceeds threshold of 85%"

# High memory usage
- alert: HighMemoryUsage
  expr: memory_usage_ratio > 0.85
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High memory usage"
    description: "Memory usage of {{ $value }}% exceeds threshold of 85%"

# Queue depth alert
- alert: HighQueueDepth
  expr: queue_depth > 100
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High queue depth"
    description: "Task queue depth of {{ $value }} exceeds threshold of 100"
```

### Alert Notification Channels

```python
class NotificationService:
    def __init__(self):
        self.channels = {
            'slack': SlackNotifier(),
            'email': EmailNotifier(),
            'pagerduty': PagerDutyNotifier()
        }
    
    async def send_alert(self, alert_config: Dict[str, Any]):
        """Send alert through configured channels"""
        for channel in alert_config.get('channels', ['slack']):
            if channel in self.channels:
                await self.channels[channel].send(
                    alert_config['title'],
                    alert_config['message'],
                    alert_config.get('severity', 'info')
                )
```

## Dashboard and Visualization

### Key Performance Indicators

#### API Performance Dashboard

1. **Request Volume**: Requests per second by endpoint
2. **Error Rates**: Error percentage by status code
3. **Latency**: p50, p95, p99 response times
4. **Throughput**: Requests handled successfully

#### Business Metrics Dashboard

1. **Credit Consumption**: Credits used by service and operation
2. **Budget Status**: Current balances and trends
3. **User Activity**: Active users and projects
4. **Feature Usage**: Adoption rates of key features

#### Infrastructure Dashboard

1. **Resource Utilization**: CPU, memory, disk usage
2. **Service Health**: Uptime and availability
3. **Queue Metrics**: Task processing rates and backlogs
4. **External Dependencies**: Third-party service status

### Grafana Dashboard Configuration

```json
{
  "dashboard": {
    "title": "Martech Engine Overview",
    "panels": [
      {
        "title": "API Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{status_code=~\"5..\"}[5m]) / rate(http_requests_total[5m])",
            "legendFormat": "Error Rate"
          }
        ]
      },
      {
        "title": "Request Latency (95th Percentile)",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "Latency"
          }
        ]
      },
      {
        "title": "Credit Consumption",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(provider_cost_credits_total[5m])",
            "legendFormat": "{{service}}"
          }
        ]
      }
    ]
  }
}
```

## Incident Management

### Incident Response Process

1. **Detection**: Automated alerts trigger incident creation
2. **Triage**: On-call engineer assesses severity and impact
3. **Response**: Execute runbook procedures
4. **Communication**: Notify stakeholders via status page
5. **Resolution**: Implement fix and verify recovery
6. **Post-mortem**: Document root cause and prevention

### Incident Tracking

```python
class IncidentManager:
    def __init__(self, db: Session):
        self.db = db
    
    async def create_incident(
        self, 
        title: str, 
        description: str, 
        severity: str,
        reporter_id: int
    ) -> Incident:
        """Create new incident record"""
        incident = Incident(
            title=title,
            description=description,
            severity=severity,
            status="open",
            reporter_id=reporter_id,
            created_at=datetime.utcnow()
        )
        
        self.db.add(incident)
        await self.db.commit()
        await self.db.refresh(incident)
        
        # Notify appropriate channels
        await self.notify_incident(incident)
        
        return incident
```

## Performance Monitoring

### User Experience Metrics

#### Frontend Performance

```typescript
// Track page load performance
interface PerformanceMetrics {
  pageLoadTime: number;
  timeToInteractive: number;
  cumulativeLayoutShift: number;
  firstContentfulPaint: number;
  largestContentfulPaint: number;
}

function trackPagePerformance(metrics: PerformanceMetrics) {
  // Send to backend metrics collector
  fetch('/api/v1/metrics/performance', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      metrics,
      page: window.location.pathname,
      userAgent: navigator.userAgent
    })
  });
}

// Measure Core Web Vitals
function measureCoreWebVitals() {
  import('web-vitals').then(({ getCLS, getFID, getFCP, getLCP, getTTFB }) => {
    getCLS(trackPagePerformance);
    getFID(trackPagePerformance);
    getFCP(trackPagePerformance);
    getLCP(trackPagePerformance);
    getTTFB(trackPagePerformance);
  });
}
```

### Database Performance

#### Query Monitoring

```python
class DatabaseMetrics:
    def __init__(self):
        self.query_duration = Histogram(
            'db_query_duration_seconds',
            'Database query duration',
            ['query_type', 'table']
        )
        
        self.query_errors = Counter(
            'db_query_errors_total',
            'Total database query errors',
            ['error_type']
        )
    
    @contextmanager
    def track_query(self, query_type: str, table: str):
        """Context manager to track query performance"""
        start_time = time.time()
        try:
            yield
            duration = time.time() - start_time
            self.query_duration.labels(
                query_type=query_type,
                table=table
            ).observe(duration)
        except Exception as e:
            self.query_errors.labels(
                error_type=type(e).__name__
            ).inc()
            raise
```

## Integration Points

### APM Tools

The monitoring system integrates with popular APM tools:

1. **New Relic**: Full-stack observability
2. **Datadog**: Infrastructure and application monitoring
3. **Application Insights**: Azure-based monitoring

### Log Management

1. **ELK Stack**: Elasticsearch, Logstash, Kibana
2. **Splunk**: Enterprise log management
3. **CloudWatch**: AWS logging and monitoring

### Infrastructure Monitoring

1. **Prometheus**: Metrics collection and storage
2. **Grafana**: Dashboard and visualization
3. **Alertmanager**: Alert routing and deduplication

## Implementation Plan

### Phase 1: Metrics Foundation (Week 1-2)

1. Implement Prometheus metrics collection
2. Set up Grafana dashboards
3. Configure basic alerting rules
4. Establish health check endpoints

### Phase 2: Logging and Tracing (Week 3-4)

1. Implement structured logging
2. Add PII redaction mechanisms
3. Set up log aggregation
4. Configure trace ID propagation

### Phase 3: Advanced Monitoring (Week 5-6)

1. Implement user experience metrics
2. Set up database performance monitoring
3. Create custom business metrics
4. Configure advanced alerting

### Phase 4: Incident Management (Week 7-8)

1. Implement incident tracking system
2. Create runbooks and procedures
3. Set up notification channels
4. Conduct incident response drills

## Acceptance Criteria

### Monitoring Coverage

- [ ] All critical services expose Prometheus metrics
- [ ] Health check endpoints available for all components
- [ ] Structured logging implemented with PII redaction
- [ ] User experience metrics collected from frontend

### Alerting System

- [ ] Performance alerts configured with appropriate thresholds
- [ ] Business alerts for credit and budget monitoring
- [ ] Infrastructure alerts for resource utilization
- [ ] Notification channels configured and tested

### Dashboard Experience

- [ ] API performance dashboard with key metrics
- [ ] Business metrics dashboard for credit consumption
- [ ] Infrastructure dashboard for resource utilization
- [ ] Custom dashboards for team-specific needs

### Incident Management

- [ ] Incident tracking system operational
- [ ] Runbooks created for common failure scenarios
- [ ] Notification system integrated with alerting
- [ ] Post-mortem process documented

## Success Metrics

- **System Availability**: 99.9% uptime target
- **Mean Time to Detection (MTTD)**: < 5 minutes for critical alerts
- **Mean Time to Resolution (MTTR)**: < 30 minutes for critical incidents
- **Alert Accuracy**: < 5% false positive rate for critical alerts
- **Performance**: 95th percentile API response time < 500ms

## Related Documentation

- `09_UNIFIED_ERROR_HANDLING.md` - Error handling and alerting
- `06_ORCHESTRATOR_STATE_MACHINE.md` - Scan orchestration monitoring
- `07_DATA_BANK_AND_CACHING.md` - Cache performance metrics
- `ARCHITECTURE_IMPROVEMENTS_SUMMARY.md` - Observability patterns
