# Evidence Drawer Component

## Overview
This document specifies the architecture, implementation, and integration patterns for the Evidence Drawer component, a global UI element that provides access to citations, sources, and supporting data throughout the Martech Engine application.

## Component Purpose
The Evidence Drawer serves as a centralized repository for all citations, data sources, and supporting evidence referenced in the application. It ensures transparency, verifiability, and auditability of all analytical findings and recommendations.

## Key Features

### 1. Global Accessibility
- Persistent floating toggle accessible from all application pages
- Slide-in panel from the right side of the viewport
- Keyboard shortcut access (Ctrl+E)
- Context-aware content based on current view

### 2. Evidence Organization
- Categorization by source type (scan results, market research, content analysis)
- Timestamp-based sorting with TTL indicators
- Search and filtering capabilities
- Tag-based organization

### 3. Source Verification
- Direct links to original sources where possible
- Source credibility indicators
- Timestamp and provenance tracking
- Version history for dynamic sources

### 4. Export Functionality
- Individual evidence item export
- Bulk export of selected items
- Report bundle generation
- Multiple export formats (PDF, CSV, JSON)

## Technical Architecture

### 1. Frontend Implementation
- **React Component**: Slide-in drawer with virtualized list
- **State Management**: Redux slice for evidence data
- **Real-time Updates**: SSE integration for new evidence
- **Persistence**: Local storage for recently viewed items

### 2. Backend Services
- **Evidence API**: RESTful endpoints for evidence retrieval
- **Storage**: Database tables for evidence metadata
- **Indexing**: Search index for evidence content
- **Caching**: Redis cache for frequently accessed evidence

## Data Structure

### Evidence Item Model
```json
{
  "id": "ev_12345",
  "type": "dcs_issue",
  "title": "Missing alt attributes on images",
  "description": "5 images found without alt attributes on https://example.com/page",
  "severity": "warning",
  "source": {
    "id": "scan_6789",
    "type": "dcs_scan",
    "timestamp": "2023-01-01T10:30:00Z"
  },
  "context": {
    "url": "https://example.com/page",
    "selector": "img:nth-child(3)",
    "screenshot_url": "https://storage.example.com/screenshots/ev_12345.png"
  },
  "citations": [
    {
      "title": "WCAG 2.1 - Non-text Content",
      "url": "https://www.w3.org/WAI/WCAG21/quickref/#non-text-content",
      "retrieved": "2023-01-01T10:00:00Z"
    }
  ],
  "related": ["ev_12346", "ev_12347"],
  "ttl": 1440,
  "created_at": "2023-01-01T10:30:00Z"
}
```

## Integration Patterns

### 1. Dashboard Integration
- **Site Health Widget**: Link evidence for DCS/ACS scores
- **Recent Scans Widget**: Evidence for scan findings
- **Top Keywords Widget**: Evidence for keyword positions
- **Competitor Insights Widget**: Evidence for competitive analysis

### 2. DCS & ACS Integration
- **Audit Results**: Evidence for each identified issue
- **Score Breakdown**: Evidence for scoring components
- **Recommendations**: Evidence for suggested actions

### 3. SEO Toolkit Integration
- **Rank Tracker**: Evidence for keyword positions
- **Site Audit**: Evidence for audit findings
- **Keyword Research**: Evidence for search volume data

### 4. Content Toolkit Integration
- **AI Writer Studio**: Evidence for content suggestions
- **Content Audit**: Evidence for content quality issues
- **Content Repurpose**: Evidence for source content

### 5. Market Research Integration
- **Competitor Research**: Evidence for competitive insights
- **Market Explorer**: Evidence for market data

### 6. Reporting Integration
- **Report Templates**: Evidence for report findings
- **Scheduled Reports**: Evidence bundles for reports

## User Experience

### 1. Interaction Patterns
- **Passive Discovery**: Evidence automatically collected during operations
- **Active Exploration**: Users can browse evidence related to current context
- **Direct Access**: Click-through from UI elements to supporting evidence
- **Export Workflow**: Package evidence for external sharing

### 2. Visual Design
- **Consistent Styling**: Matches overall application design system
- **Clear Hierarchy**: Organized presentation of evidence items
- **Visual Indicators**: TTL status, source type, severity
- **Responsive Layout**: Works on all device sizes

## Performance Considerations

### 1. Data Management
- **Pagination**: Virtual scrolling for large evidence sets
- **Filtering**: Server-side filtering to reduce data transfer
- **Caching**: Client-side cache for recently accessed evidence
- **Compression**: Gzip compression for evidence data

### 2. Real-time Updates
- **SSE Channels**: Dedicated channel for evidence updates
- **Delta Updates**: Only send changed evidence items
- **Batch Processing**: Group related evidence updates

## Security and Privacy

### 1. Data Protection
- **Access Control**: Evidence visibility based on project permissions
- **Data Masking**: Sensitive information obfuscation
- **Audit Logging**: Track evidence access and export

### 2. Privacy Compliance
- **Data Retention**: Automatic cleanup of expired evidence
- **User Consent**: Opt-in for evidence collection
- **GDPR Compliance**: Right to deletion and portability

## API Endpoints

### GET /api/v1/evidence
**Description**: List evidence items
**Query Parameters**:
- `type` (optional): Filter by evidence type
- `source` (optional): Filter by source ID
- `limit` (optional, default: 50)
- `offset` (optional, default: 0)

### GET /api/v1/evidence/{id}
**Description**: Get specific evidence item

### POST /api/v1/evidence/export
**Description**: Export evidence bundle
**Request**:
```json
{
  "items": ["ev_123", "ev_456"],
  "format": "pdf"
}
```

## Implementation Roadmap

### Phase 1: Core Component
- Basic drawer implementation
- Evidence data model
- API endpoints
- Integration with Dashboard

### Phase 2: Advanced Features
- Search and filtering
- Export functionality
- Real-time updates
- Cross-component integration

### Phase 3: Enhancement
- Performance optimization
- Advanced categorization
- Mobile experience
- Accessibility improvements

## Testing Strategy

### 1. Unit Tests
- Component rendering
- State management
- Event handling
- Data transformation

### 2. Integration Tests
- API integration
- Cross-component linking
- Real-time updates
- Export functionality

### 3. User Acceptance Tests
- Evidence discovery
- Export workflow
- Performance under load
- Accessibility compliance
