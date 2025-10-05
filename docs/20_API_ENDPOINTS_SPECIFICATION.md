# API Endpoints Specification

> DEPRECATED: Prefer generated OpenAPI (`backend/docs/openapi.json`) or live Swagger/Redoc. An archived copy of this document is available at `docs/archive/20_API_ENDPOINTS_SPECIFICATION.md`.
>
> **NOTE (2025-09-24):** Multi-domain project endpoints now live under `/api/v1/projects`. Regenerate `backend/docs/openapi.json` after merging to keep the canonical spec aligned.
>
> **PUBLISHED (2025-09-24 11:12 UTC):** Latest artifacts exported to `backend/docs/openapi.json` and `backend/docs/openapi.yaml` via `python -m app.tools.export_openapi`.

## Overview
This document provides a comprehensive specification of all RESTful API endpoints for the Martech Engine application, organized by functional domain.

## Authentication Headers
All authenticated endpoints require the following header:
```
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json
```

## Error Response Format
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "details": {
      "field": "specific field error details"
    }
  }
}
```

## 1. Authentication & User Management

### POST /api/v1/auth/register
**Description**: User registration
**Request**:
```json
{
  "email": "user@example.com",
  "password": "securePassword123",
  "full_name": "John Doe"
}
```
**Response**: 201 Created
```json
{
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "John Doe",
    "is_verified": false,
    "created_at": "2023-01-01T00:00:00Z"
  }
}
```

### POST /api/v1/auth/login
**Description**: User login
**Request**:
```json
{
  "email": "user@example.com",
  "password": "securePassword123"
}
```
**Response**: 200 OK
```json
{
  "access_token": "jwt.token.here",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "John Doe",
    "is_verified": true
  }
}
```

### POST /api/v1/auth/verify-email
**Description**: Email verification
**Request**:
```json
{
  "token": "verification_token"
}
```
**Response**: 200 OK
```json
{
  "message": "Email verified successfully"
}
```

### GET /api/v1/users/me
**Description**: Get current user profile
**Response**: 200 OK
```json
{
  "id": 1,
  "email": "user@example.com",
  "full_name": "John Doe",
  "is_verified": true,
  "created_at": "2023-01-01T00:00:00Z"
}
```

### PUT /api/v1/users/me
**Description**: Update user profile
**Request**:
```json
{
  "full_name": "John Smith",
  "email": "newemail@example.com"
}
```
**Response**: 200 OK
```json
{
  "id": 1,
  "email": "newemail@example.com",
  "full_name": "John Smith",
  "is_verified": true,
  "created_at": "2023-01-01T00:00:00Z"
}
```

## 2. Credit System

### GET /api/v1/credits/balance
**Description**: Get current credit balance
**Response**: 200 OK
```json
{
  "balance": 1250,
  "currency": "USD"
}
```

### GET /api/v1/credits/transactions
**Description**: Get credit transaction history
**Query Parameters**: 
- `limit` (optional, default: 50)
- `offset` (optional, default: 0)
**Response**: 200 OK
```json
{
  "transactions": [
    {
      "id": 1,
      "amount": -50,
      "description": "Site audit for example.com",
      "created_at": "2023-01-02T10:30:00Z"
    }
  ],
  "total": 1
}
```

### POST /api/v1/credits/purchase
**Description**: Purchase credit pack
**Request**:
```json
{
  "pack_id": "credit_1000"
}
```
**Response**: 200 OK
```json
{
  "order_id": "order_123",
  "amount": 1000,
  "price": 10.00
}
```

## 3. Project Management

### GET /api/v1/projects
**Description**: List all projects
**Response**: 200 OK
```json
{
  "projects": [
    {
      "id": 1,
      "name": "Example Project",
      "domain": "example.com",
      "created_at": "2023-01-01T00:00:00Z"
    }
  ]
}
```

### POST /api/v1/projects
**Description**: Create new project
**Request**:
```json
{
  "name": "New Project",
  "domain": "newproject.com"
}
```
**Response**: 201 Created
```json
{
  "id": 2,
  "name": "New Project",
  "domain": "newproject.com",
  "created_at": "2023-01-03T00:00:00Z"
}
```

### GET /api/v1/projects/{id}
**Description**: Get project details
**Response**: 200 OK
```json
{
  "id": 1,
  "name": "Example Project",
  "domain": "example.com",
  "created_at": "2023-01-01T00:00:00Z",
  "last_scan": {
    "id": 10,
    "status": "completed",
    "completed_at": "2023-01-02T15:30:00Z"
  }
}
```

### GET /api/v1/projects/{id}/domains
**Description**: List all domains associated with the project (primary + competitors)
**Response**: 200 OK
```json
[
  {
    "id": 12,
    "domain": "example.com",
    "type": "primary",
    "position": 0,
    "is_primary": true,
    "validation_state": "pending",
    "integrations": {}
  }
]
```

### POST /api/v1/projects/{id}/domains
**Description**: Add a new domain to the project
**Request**:
```json
{
  "domain": "rival.com",
  "type": "competitor",
  "position": 1,
  "integrations": {
    "gsc_verified": false
  }
}
```
**Response**: 201 Created
```json
{
  "id": 13,
  "domain": "rival.com",
  "type": "competitor",
  "position": 1,
  "is_primary": false,
  "validation_state": "pending",
  "integrations": {
    "gsc_verified": false
  }
}
```

### PATCH /api/v1/projects/{id}/domains/{domain_id}
**Description**: Update domain integrations, position, or promote to primary
**Request**:
```json
{
  "promote_to_primary": true,
  "position": 0,
  "integrations": {
    "gsc_verified": true
  }
}
```
**Response**: 200 OK
```json
{
  "id": 13,
  "domain": "rival.com",
  "type": "primary",
  "position": 0,
  "is_primary": true,
  "validation_state": "pending",
  "integrations": {
    "gsc_verified": true
  }
}
```

### DELETE /api/v1/projects/{id}/domains/{domain_id}
**Description**: Remove a domain from the project
**Response**: 204 No Content

### GET /api/v1/projects/{id}/domains/suggestions
**Description**: Retrieve AI-suggested competitor domains
**Query Parameters**:
- `limit` (optional, default: 4, max: 10)
**Response**: 200 OK
```json
[
  {
    "domain": "competitor1.example.com",
    "confidence": 0.82
  }
]
```

### POST /api/v1/projects/{id}/validate-domain
**Description**: Queue validation for the primary domain or a specific domain by ID
**Request**:
```json
{
  "domain_id": 13,
  "method": "dns"
}
```
**Response**: 200 OK
```json
{
  "id": 44,
  "project_id": 1,
  "domain_id": 13,
  "domain": "rival.com",
  "primary_domain": "example.com",
  "method": "dns",
  "status": "queued",
  "message": "Validation queued",
  "checks": {}
}
```

### GET /api/v1/projects/{id}/domain-validation/latest
**Description**: Fetch the latest domain validation result for the project
**Response**: 200 OK
```json
{
  "id": 44,
  "project_id": 1,
  "domain_id": 13,
  "domain": "rival.com",
  "primary_domain": "example.com",
  "method": "dns",
  "status": "queued",
  "message": "Validation queued",
  "checks": {}
}
```

## 4. DCS & ACS Engine

### POST /api/v1/projects/{id}/scans
**Description**: Initiate site audit
**Request**:
```json
{
  "scan_type": "deep",
  "options": {
    "include_subdomains": true
  }
}
```
**Response**: 202 Accepted
```json
{
  "scan_id": 15,
  "status": "queued",
  "estimated_completion": "2023-01-03T02:00:00Z"
}
```

### GET /api/v1/projects/{id}/scans
**Description**: List project scans
**Response**: 200 OK
```json
{
  "scans": [
    {
      "id": 15,
      "type": "deep",
      "status": "running",
      "created_at": "2023-01-03T00:00:00Z",
      "progress": 65
    }
  ]
}
```

### GET /api/v1/scans/{id}
**Description**: Get scan details
**Response**: 200 OK
```json
{
  "id": 15,
  "project_id": 1,
  "type": "deep",
  "status": "completed",
  "dcs_score": 28.5,
  "acs_score": "A+",
  "completed_at": "2023-01-03T01:30:00Z",
  "issues": {
    "critical": 3,
    "warning": 12,
    "recommended": 25
  }
}
```

### GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/overview
**Description**: Retrieve the AI Citation Score (ACS) overview for a completed scan. Returns the normalized ACS score (0.0–5.0) and readiness indicators derived from schema coverage and LLM readiness metrics.
**Response**: 200 OK
```json
{
  "project_id": 1,
  "acs_score": 4.2,
  "readiness": {
    "schema_coverage": 0.71,
    "llm_txt": false,
    "author_markup": true,
    "citation_score": "B"
  },
  "updated_at": "2025-09-25T16:40:00Z"
}
```

### GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/recommendations
**Description**: Return prioritized ACS recommendations based on the scan metrics (schema coverage, citations, author markup). Each recommendation includes an ID, title, and priority.
**Response**: 200 OK
```json
{
  "project_id": 1,
  "recommendations": [
    {
      "id": "1",
      "title": "Increase schema coverage across templates",
      "priority": "high"
    },
    {
      "id": "2",
      "title": "Add citations and references to key pages",
      "priority": "medium"
    }
  ],
  "updated_at": "2025-09-25T16:40:00Z"
}
```

### POST /api/v1/dcs-acs/projects/{project_id}/llm-txt/generate
**Description**: Generate a draft `llm.txt` advisory policy for AI bots. Accepts an optional `domain` override; falls back to the project's primary domain. Uses Vertex AI (or local LLM in DEV) to produce plain text suitable for publishing under `/llm.txt`.
**Request**:
```json
{
  "domain": "example.com"
}
```
**Response**: 200 OK
```json
{
  "project_id": 1,
  "domain": "example.com",
  "content": "# llm.txt\nUser-agent: GPTBot\nAllow: /knowledge-base/\nDisallow: /admin/\n...",
  "provider": "vertex-ai",
  "updated_at": "2025-09-25T16:42:10Z"
}
```

### POST /api/v1/dcs-acs/projects/{project_id}/bot-logs/parse
**Description**: Parse raw access log text to identify AI bot activity (GPTBot, ClaudeBot, PerplexityBot, Google-Extended). The adapter runs through the gateway so credits, metrics, and logging remain consistent.
**Request**:
```json
{
  "log_text": "127.0.0.1 - - [25/Sep/2025:16:30:10 +0000] \"GET /blog HTTP/1.1\" 200 512 \"-\" \"GPTBot/1.0\""
}
```
**Response**: 200 OK
```json
{
  "provider": "ai_botlogs",
  "endpoint": "parse",
  "ok": true,
  "totals": {
    "GPTBot": 12,
    "ClaudeBot": 0,
    "PerplexityBot": 3,
    "Google-Extended": 1
  },
  "total_hits": 16,
  "updated_at": "2025-09-25T16:45:55Z"
}
```

## 5. SEO Toolkit

### POST /api/v1/projects/{id}/keywords
**Description**: Add keywords for tracking
**Request**:
```json
{
  "keywords": ["seo tools", "marketing platform"],
  "location": "United States"
}
```
**Response**: 201 Created
```json
{
  "added": 2,
  "duplicates": 0
}
```

### GET /api/v1/projects/{id}/keywords
**Description**: Get tracked keywords
**Query Parameters**: 
- `limit` (optional, default: 50)
- `offset` (optional, default: 0)
**Response**: 200 OK
```json
{
  "keywords": [
    {
      "id": 100,
      "keyword": "seo tools",
      "location": "United States",
      "current_position": 15,
      "previous_position": 18
    }
  ]
}
```

## 6. Content Toolkit

### POST /api/v1/projects/{id}/content
**Description**: Create new content item
**Request**:
```json
{
  "title": "SEO Best Practices Guide",
  "type": "blog_post",
  "status": "draft"
}
```
**Response**: 201 Created
```json
{
  "id": 200,
  "title": "SEO Best Practices Guide",
  "type": "blog_post",
  "status": "draft",
  "created_at": "2023-01-03T10:00:00Z"
}
```

### GET /api/v1/projects/{id}/content
**Description**: List content items
**Response**: 200 OK
```json
{
  "content": [
    {
      "id": 200,
      "title": "SEO Best Practices Guide",
      "type": "blog_post",
      "status": "draft",
      "created_at": "2023-01-03T10:00:00Z"
    }
  ]
}
```

## 7. Market Research

### POST /api/v1/projects/{id}/competitors
**Description**: Add competitor for analysis
**Request**:
```json
{
  "domain": "competitor.com",
  "name": "Competitor Site"
}
```
**Response**: 201 Created
```json
{
  "id": 300,
  "domain": "competitor.com",
  "name": "Competitor Site",
  "created_at": "2023-01-03T11:00:00Z"
}
```

### GET /api/v1/projects/{id}/competitors
**Description**: List competitors
**Response**: 200 OK
```json
{
  "competitors": [
    {
      "id": 300,
      "domain": "competitor.com",
      "name": "Competitor Site",
      "dcs_score": 25.1,
      "acs_score": "B+"
    }
  ]
}
```

## 8. Reporting

### POST /api/v1/reports
**Description**: Generate new report
**Request**:
```json
{
  "template_id": "monthly_seo",
  "project_id": 1,
  "date_range": {
    "start": "2022-12-01",
    "end": "2022-12-31"
  }
}
```
**Response**: 202 Accepted
```json
{
  "report_id": 400,
  "status": "generating",
  "estimated_completion": "2023-01-03T12:00:00Z"
}
```

### GET /api/v1/reports
**Description**: List reports
**Response**: 200 OK
```json
{
  "reports": [
    {
      "id": 400,
      "name": "December 2022 SEO Report",
      "status": "completed",
      "generated_at": "2023-01-03T11:45:00Z"
    }
  ]
}
```

## 9. Real-time Events (SSE)

### GET /api/v1/events
**Description**: Server-Sent Events stream for real-time updates
**Response**: text/event-stream
```
event: scan_status
data: {"scan_id": 15, "status": "running", "progress": 75}

 event: credit_update
data: {"balance": 1200, "transaction_id": 500}

```

## 10. Evidence Drawer

### GET /api/v1/evidence/{item_id}
**Description**: Get evidence details for a specific item
**Response**: 200 OK
```json
{
  "id": "ev_123",
  "source": "dcs_scan_15",
  "type": "issue",
  "title": "Missing alt attributes on images",
  "description": "5 images found without alt attributes",
  "severity": "warning",
  "url": "https://example.com/page",
  "timestamp": "2023-01-03T01:25:00Z",
  "citations": [
    {
      "source": "WCAG_2_1",
      "url": "https://www.w3.org/WAI/WCAG21/quickref/#non-text-content"
    }
  ]
}
```

## Rate Limiting
- **Authenticated Requests**: 1000 requests per hour
- **Unauthenticated Requests**: 100 requests per hour
- **Response Headers**:
  - `X-RateLimit-Limit`: Request limit
  - `X-RateLimit-Remaining`: Requests remaining
  - `X-RateLimit-Reset`: Unix timestamp when limit resets

## Versioning
API version is specified in the URL path: `/api/v1/`

## CORS Policy
- **Allowed Origins**: Frontend application domains only
- **Allowed Methods**: GET, POST, PUT, DELETE, OPTIONS
- **Allowed Headers**: Authorization, Content-Type, X-Requested-With
