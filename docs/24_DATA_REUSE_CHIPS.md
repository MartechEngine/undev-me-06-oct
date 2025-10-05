# Data Reuse Chips Specification

## Overview
This document defines the architecture, implementation patterns, and best practices for Data Reuse Chips, which provide transparent indication of data freshness and enable users to make informed decisions about data refresh in the Martech Engine application.

## Component Purpose
Data Reuse Chips serve as visual indicators that show the age and validity of data used in various application components. They enable users to understand when data was last refreshed and provide options to update stale data, with clear credit cost implications.

## Key Features

### 1. Visual Indicators
- **Freshness Status**: Color-coded indicators (green=fresh, yellow=aging, red=stale)
- **Time-to-Live**: Countdown timer showing remaining validity
- **Data Source**: Icon indicating the source system
- **Credit Cost**: Display of credit cost for data refresh

### 2. Interactive Controls
- **Refresh Toggle**: One-click option to force data refresh
- **Details Tooltip**: Expanded information on data provenance
- **History View**: Access to previous data versions
- **Preference Settings**: User preferences for auto-refresh

### 3. Context Awareness
- **Component Integration**: Automatic integration with parent components
- **Smart Defaults**: Appropriate TTL based on data type
- **Usage Tracking**: Monitor how often chips are refreshed
- **Cost Estimation**: Real-time credit cost calculation

## Technical Architecture

### 1. Frontend Implementation
- **React Component**: Reusable chip component with configurable props
- **State Management**: Local state for chip status and user interactions
- **Real-time Updates**: SSE integration for TTL countdown
- **Caching**: Client-side cache for chip configurations

### 2. Backend Services
- **TTL Management**: Centralized TTL policy service
- **Credit Calculation**: Dynamic credit cost calculation
- **Data Versioning**: Version tracking for refreshed data
- **Usage Analytics**: Tracking of refresh patterns

## Data Structure

### Chip Configuration Model
```json
{
  "id": "chip_scan_123",
  "source": {
    "type": "dcs_scan",
    "id": "scan_123",
    "name": "Site Audit Results"
  },
  "timestamp": "2023-01-01T10:30:00Z",
  "ttl": 1440,
  "remaining": 720,
  "status": "fresh",
  "credit_cost": 50,
  "auto_refresh": false,
  "preferences": {
    "auto_refresh_threshold": 60,
    "notify_on_stale": true
  }
}
```

## Implementation Patterns

### 1. Dashboard Integration
- **Widget Headers**: Chips in widget title areas
- **Metric Cards**: Chips for individual metrics
- **Summary Views**: Aggregate chips for overview data

### 2. DCS & ACS Integration
- **Audit Results**: Chips for scan data
- **Score Components**: Chips for individual scoring elements
- **Issue Details**: Chips for supporting evidence

### 3. SEO Toolkit Integration
- **Rank Tracker**: Chips for keyword data
- **Site Audit**: Chips for audit findings
- **Keyword Research**: Chips for search volume data

### 4. Content Toolkit Integration
- **AI Writer Studio**: Chips for research data
- **Content Audit**: Chips for content analysis
- **Content Repurpose**: Chips for source content

### 5. Market Research Integration
- **Competitor Research**: Chips for competitive data
- **Market Explorer**: Chips for market insights

### 6. Reporting Integration
- **Report Templates**: Chips for report data sources
- **Scheduled Reports**: Chips for automated report data

## User Experience

### 1. Visual Design
- **Consistent Styling**: Match application design system
- **Clear Status**: Intuitive color coding
- **Compact Size**: Minimal screen real estate usage
- **Accessible**: Screen reader support and keyboard navigation

### 2. Interaction Patterns
- **Hover States**: Additional information on hover
- **Click Actions**: Direct access to refresh or details
- **Keyboard Navigation**: Full keyboard operability
- **Touch Support**: Appropriate sizing for touch devices

## TTL Management

### 1. Standard TTL Policies
| Data Type | Default TTL (minutes) | Auto-refresh Eligible |
|-----------|----------------------|----------------------|
| DCS Scan Results | 1440 (24 hours) | Yes |
| ACS Analysis | 2880 (48 hours) | Yes |
| Keyword Rankings | 720 (12 hours) | Yes |
| Competitor Data | 2880 (48 hours) | Yes |
| Market Research | 4320 (72 hours) | Yes |
| Content Analysis | 2880 (48 hours) | Yes |
| User-Generated Content | 10080 (7 days) | No |

### 2. Dynamic TTL Adjustment
- **Usage Patterns**: Extend TTL for frequently accessed data
- **Data Stability**: Adjust based on data volatility
- **User Preferences**: Honor user auto-refresh settings
- **System Load**: Reduce refresh frequency during high load

## Credit System Integration

### 1. Cost Calculation
- **Base Cost**: Standard cost per data refresh
- **Volume Discounts**: Reduced cost for bulk refreshes
- **Subscription Benefits**: Reduced or free refreshes for premium users
- **Welcome Credits**: Special handling for new user credits

### 2. Cost Transparency
- **Upfront Display**: Show cost before refresh initiation
- **Credit Balance Check**: Prevent actions with insufficient credits
- **Estimation Accuracy**: Real-time cost updates
- **Batch Pricing**: Special pricing for multiple refreshes

## Performance Considerations

### 1. Client-Side Optimization
- **Efficient Updates**: Only update visible chips
- **Smart Polling**: Adjust update frequency based on visibility
- **Memory Management**: Clean up unused chip data
- **Bundle Optimization**: Code splitting for chip components

### 2. Server-Side Efficiency
- **Batch Processing**: Group chip status updates
- **Caching Strategy**: Cache chip configurations
- **Database Indexing**: Optimize queries for chip data
- **Load Distribution**: Distribute refresh operations

## Security and Privacy

### 1. Data Protection
- **Access Control**: Chip visibility based on data permissions
- **Audit Logging**: Track chip interactions and refreshes
- **Data Masking**: Hide sensitive information in chip details

### 2. Privacy Compliance
- **Data Retention**: Automatic cleanup of expired chip data
- **User Consent**: Opt-in for auto-refresh features
- **GDPR Compliance**: Right to deletion and portability

## API Endpoints

### GET /api/v1/chips
**Description**: Get chip status for specified data sources
**Query Parameters**:
- `sources` (required): Array of source identifiers

### POST /api/v1/chips/refresh
**Description**: Initiate data refresh for specified chips
**Request**:
```json
{
  "chips": ["chip_scan_123", "chip_keyword_456"],
  "force": true
}
```

### PUT /api/v1/chips/preferences
**Description**: Update chip preferences
**Request**:
```json
{
  "auto_refresh_threshold": 60,
  "notify_on_stale": true
}
```

## Implementation Roadmap

### Phase 1: Core Implementation
- Basic chip component
- TTL management service
- Integration with Dashboard
- Credit cost calculation

### Phase 2: Advanced Features
- Auto-refresh preferences
- History tracking
- Performance optimization
- Cross-component integration

### Phase 3: Enhancement
- Dynamic TTL adjustment
- Advanced analytics
- Mobile experience
- Accessibility improvements

## Testing Strategy

### 1. Unit Tests
- Component rendering
- State management
- TTL calculations
- Credit cost estimation

### 2. Integration Tests
- API integration
- Cross-component linking
- Real-time updates
- Credit system integration

### 3. User Acceptance Tests
- Visual consistency
- Interaction patterns
- Performance under load
- Accessibility compliance
