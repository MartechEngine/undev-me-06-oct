# DCS Scoring Resilience Framework

## Overview

This document defines how the Digital Competitive Score (DCS) adapts when external API dependencies are unavailable, ensuring users always receive meaningful results even during service outages.

## Core Principles

### 1. Never Fail Completely
- Always provide some form of DCS score
- Clearly communicate data limitations
- Maintain user trust through transparency

### 2. Graceful Degradation
- Progressively reduce functionality rather than complete failure
- Adapt scoring weights based on available data
- Preserve most critical insights

### 3. Quality Over Quantity
- Better to provide fewer metrics with high confidence
- Clear indicators of data reliability
- Honest communication about limitations

## DCS Component Resilience

### Base DCS Components
```json
{
  "technical_seo": {
    "weight": 0.25,
    "fallback_sources": ["on_page_crawl", "lighthouse_audit"],
    "min_confidence": 0.9
  },
  "content_quality": {
    "weight": 0.20,
    "fallback_sources": ["content_analysis", "readability_scores"],
    "min_confidence": 0.8
  },
  "keywords": {
    "weight": 0.20,
    "fallback_sources": ["gsc_data", "cached_metrics", "estimation"],
    "min_confidence": 0.5
  },
  "backlinks": {
    "weight": 0.15,
    "fallback_sources": ["cached_profiles", "domain_age", "estimation"],
    "min_confidence": 0.4
  },
  "serp_performance": {
    "weight": 0.20,
    "fallback_sources": ["gsc_data", "cached_serp", "estimation"],
    "min_confidence": 0.5
  }
}
```

### Resilience Levels

#### Level 1: Full Data (Confidence 90-100%)
- All external APIs available
- Real-time data from DataForSEO
- Complete DCS with all components

#### Level 2: High Resilience (Confidence 75-90%)
- Primary API down, alternative APIs available
- Recent cached data (< 7 days)
- Adjusted component weights

#### Level 3: Medium Resilience (Confidence 60-75%)
- Multiple APIs down
- Older cached data (7-30 days)
- Web scraping supplements
- Some estimated metrics

#### Level 4: Basic Resilience (Confidence 40-60%)
- All external APIs unavailable
- Cached data only (< 90 days)
- Heavy reliance on estimation
- Focus on crawlable metrics

#### Level 5: Minimal Resilience (Confidence 20-40%)
- No external data available
- Pure estimation based on:
  - Domain age and structure
  - Content analysis
  - Technical SEO factors
  - Historical patterns

## Dynamic Weight Adjustment

### Scenario 1: Keywords API Down
```python
adjusted_weights = {
    "technical_seo": 0.30,  # +0.05
    "content_quality": 0.25,  # +0.05
    "keywords": 0.10,  # -0.10 (estimated only)
    "backlinks": 0.15,  # unchanged
    "serp_performance": 0.20  # unchanged
}
```

### Scenario 2: Backlinks + SERP APIs Down
```python
adjusted_weights = {
    "technical_seo": 0.40,  # +0.15
    "content_quality": 0.35,  # +0.15
    "keywords": 0.20,  # unchanged
    "backlinks": 0.03,  # -0.12 (minimal estimation)
    "serp_performance": 0.02  # -0.18 (minimal estimation)
}
```

### Scenario 3: All External APIs Down
```python
adjusted_weights = {
    "technical_seo": 0.50,  # +0.25 (fully crawlable)
    "content_quality": 0.40,  # +0.20 (fully analyzable)
    "keywords": 0.05,  # -0.15 (basic estimation)
    "backlinks": 0.03,  # -0.12 (domain age proxy)
    "serp_performance": 0.02  # -0.18 (basic estimation)
}
```

## Fallback Data Sources

### Technical SEO (Always Available)
- **Primary**: On-page crawling
- **Metrics**: Page speed, mobile-friendliness, meta tags, schema
- **Confidence**: 95%+ (self-contained analysis)

### Content Quality (Always Available)
- **Primary**: Content analysis algorithms
- **Metrics**: Readability, uniqueness, structure, keyword density
- **Confidence**: 90%+ (text analysis)

### Keywords (Fallback Chain)
1. **DataForSEO Keywords API** (Primary)
2. **Google Search Console** (if connected)
3. **Cached keyword data** (< 30 days)
4. **Google Trends API** (free tier)
5. **Algorithmic estimation** (content analysis + competition)

### Backlinks (Fallback Chain)
1. **DataForSEO Backlinks API** (Primary)
2. **Ahrefs/Moz APIs** (Secondary)
3. **Cached backlink profiles** (< 90 days)
4. **Common Crawl mining** (batch processing)
5. **Domain authority estimation** (age + content + social signals)

### SERP Performance (Fallback Chain)
1. **DataForSEO SERP API** (Primary)
2. **Google Search Console** (first-party data)
3. **Cached SERP results** (< 7 days)
4. **Limited web scraping** (rate-limited)
5. **Ranking estimation** (on-page score + domain authority)

## Estimation Algorithms

### Keyword Difficulty Estimation
```python
def estimate_keyword_difficulty(keyword, content_analysis):
    base_difficulty = 50  # neutral starting point
    
    # Content optimization signals
    if keyword in content_analysis['title']:
        base_difficulty -= 10
    if keyword in content_analysis['h1']:
        base_difficulty -= 5
    if content_analysis['keyword_density'] > 0.02:
        base_difficulty += 10
    
    # Competition indicators (from SERP scraping if available)
    if serp_data_available:
        top_domains = get_top_ranking_domains(keyword)
        avg_domain_authority = estimate_domain_authority(top_domains)
        base_difficulty += (avg_domain_authority - 50) * 0.5
    
    return max(0, min(100, base_difficulty))
```

### Domain Authority Estimation
```python
def estimate_domain_authority(domain):
    score = 0
    
    # Domain age (whois lookup)
    domain_age_years = get_domain_age(domain)
    score += min(20, domain_age_years * 2)
    
    # Content quality indicators
    content_score = analyze_content_quality(domain)
    score += content_score * 0.3
    
    # Technical SEO score
    tech_score = analyze_technical_seo(domain)
    score += tech_score * 0.2
    
    # Social presence (if detectable)
    social_score = estimate_social_presence(domain)
    score += social_score * 0.1
    
    # Traffic indicators (if available from other sources)
    traffic_score = estimate_traffic_patterns(domain)
    score += traffic_score * 0.2
    
    return max(0, min(100, score))
```

## User Communication Strategy

### Score Presentation
```json
{
  "dcs_score": 78,
  "confidence_level": "medium",
  "confidence_percentage": 72,
  "data_freshness": "mixed",
  "components": {
    "technical_seo": {
      "score": 85,
      "confidence": 95,
      "source": "live_crawl",
      "last_updated": "2025-01-15T14:26:19Z"
    },
    "keywords": {
      "score": 65,
      "confidence": 45,
      "source": "estimated",
      "last_updated": "2025-01-10T10:30:00Z",
      "warning": "Estimated due to API unavailability"
    }
  },
  "missing_data": ["real_time_backlinks", "current_serp_positions"],
  "retry_available": true
}
```

### UI Indicators
- **Green Badge**: High confidence (80%+)
- **Yellow Badge**: Medium confidence (60-80%)
- **Orange Badge**: Low confidence (40-60%)
- **Red Badge**: Very low confidence (<40%)
- **Clock Icon**: Stale data (>7 days old)
- **Refresh Button**: Retry when APIs recover

### User Messages
```
✅ "Complete analysis with real-time data"
⚠️ "Analysis complete with some estimated metrics due to temporary API issues"
🔄 "Partial analysis - some data sources unavailable. Click retry in a few minutes."
⏰ "Analysis using cached data - results may not reflect recent changes"
```

## Credit System Integration

### Credit Consumption Rules
- **Full Analysis**: 100% credit consumption
- **High Resilience**: 85% credit consumption
- **Medium Resilience**: 70% credit consumption
- **Basic Resilience**: 50% credit consumption
- **Minimal Resilience**: 25% credit consumption

### Refund Policy
- Automatic partial refunds for degraded service
- Option to retry at no additional cost when APIs recover
- Clear communication about credit usage

## Monitoring and Alerting

### Real-time Metrics
```python
resilience_metrics = {
    "api_availability": {
        "dataforseo_keywords": 0.98,
        "dataforseo_serp": 0.95,
        "dataforseo_backlinks": 0.97
    },
    "fallback_activation": {
        "keywords_estimation": 0.02,
        "cached_serp_usage": 0.05,
        "backlink_estimation": 0.03
    },
    "confidence_distribution": {
        "high": 0.85,
        "medium": 0.12,
        "low": 0.03
    }
}
```

### Alert Thresholds
- **Warning**: Confidence drops below 80% for >5% of scans
- **Critical**: Confidence drops below 60% for >10% of scans
- **Emergency**: Confidence drops below 40% for >20% of scans

## Testing Strategy

### Resilience Testing
1. **API Simulation**: Mock API failures in test environment
2. **Gradual Degradation**: Test each resilience level
3. **User Acceptance**: Validate UI indicators and messaging
4. **Performance Impact**: Ensure fallbacks don't slow down scans significantly

### Quality Validation
1. **Estimation Accuracy**: Compare estimates with real data when available
2. **User Feedback**: Track satisfaction with degraded results
3. **Confidence Calibration**: Ensure confidence scores match actual accuracy

## Implementation Priority

### Phase 1: Foundation (Immediate)
- Implement confidence scoring system
- Add basic estimation algorithms
- Create user communication framework

### Phase 2: Fallback Sources (Week 1-2)
- Integrate cached data usage
- Implement weight adjustment logic
- Add alternative API support

### Phase 3: Advanced Estimation (Week 3-4)
- ML-based estimation models
- Web scraping fallbacks
- Enhanced user experience

### Phase 4: Optimization (Week 5-6)
- Performance optimization
- Cost management
- Advanced monitoring

This resilience framework ensures the Martech Engine provides consistent value to users regardless of external API availability, maintaining trust through transparency and adapting intelligently to changing conditions.
