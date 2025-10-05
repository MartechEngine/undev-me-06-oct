# Martech Engine - Comprehensive Project Overview

## 1. Project Introduction

The Martech Engine is a comprehensive AI-powered marketing technology platform designed to provide end-to-end SEO, content creation, and digital marketing capabilities. Built as a single-user application, it combines advanced AI models, sophisticated scoring algorithms, and real-time analytics to deliver actionable insights and automated content generation.

### Core Mission
Transform digital marketing workflows through AI-powered automation, data-driven insights, and intelligent content generation while maintaining complete user control over publishing and distribution.

### Key Differentiators
- **AI-First Architecture**: Every feature leverages advanced AI models for intelligent automation
- **Credit-Based Economy**: Transparent, pay-as-you-go pricing model at $0.1 per credit with Razorpay and PayPal integration
- **Real-Time Intelligence**: Server-Sent Events (SSE) for live progress tracking and updates
- **Project Memory System**: Context-aware AI that learns and remembers project-specific data
- **No Social Account Linking**: Content generation only - users maintain full publishing control

## 2. System Architecture Overview

### 2.1 Technology Stack
- **Backend**: Python FastAPI, PostgreSQL, Redis, Celery
- **Frontend**: React TypeScript, Tailwind CSS, Next.js
- **AI/ML**: Google Vertex AI, Imagen 2, OpenAI GPT models
- **Payments**: Razorpay and PayPal integration with webhook validation
- **Storage**: Google Cloud Storage with multi-tier data banks
- **Deployment**: Docker-first development, cloud-native production

### 2.2 Core Architectural Patterns

#### Microservices Architecture
- Modular service design with clear separation of concerns
- Independent scaling and deployment capabilities
- Service-to-service communication via REST APIs and events

#### Event-Driven Architecture
- Server-Sent Events (SSE) for real-time client updates
- Background job processing with Celery workers
- Event sourcing for audit trails and state reconstruction

#### Data-Driven Intelligence
- Multi-tier data storage (hot/warm/cold/archive)
- Vector embeddings for semantic search and content recommendations
- Project Memory Service for context-aware AI interactions

## 3. Application Structure & User Flows

### 3.1 Sitemap Structure
```
Dashboard (Project Overview)
├── Projects (Project Management)
├── DCS & ACS (Site Audit & AI Content Scoring)
├── SEO Toolkit
│   ├── Site Audit
│   ├── Rank Tracker
│   ├── Keyword Research
│   ├── Link Building
│   └── Performance Hub
├── Content Toolkit
│   ├── Content Planner
│   ├── AI Writer Studio
│   ├── Content Audit
│   ├── Content Repurpose
│   └── Asset Library
├── Market Research
│   ├── Competitor Research
│   └── AI Market Explorer
├── Social & Ads
│   ├── Social Planner
│   └── AI Creative Studio
├── AI Workspace
│   ├── Strategy Generator
│   └── Prompt Library
├── Reporting
│   ├── My Reports
│   ├── Report Templates
│   └── Scheduler
├── Admin (Admin-only)
│   ├── Admin Dashboard
│   ├── User & Role Management
│   ├── Security Management
│   ├── System Settings
│   ├── Privacy & Compliance
│   └── System Analytics
└── Settings (User Preferences)
```

### 3.2 Core User Flows

#### Onboarding Flow
1. **Registration** → Email verification required
2. **Welcome Credits** → 500 credits awarded upon verification
3. **First Project** → Domain validation and initial setup
4. **Initial Audit** → Automated DCS/ACS scoring to establish baseline

#### Content Creation Flow
1. **Strategy Generation** → AI-powered content planning
2. **Content Brief** → Structured outline with SEO optimization
3. **AI Writer Studio** → Three-panel content creation interface
4. **Content Scoring** → Real-time ACS (AI Content Score) feedback
5. **Asset Generation** → AI-powered visuals and media creation
6. **Export & Publishing** → Download for manual publishing (no direct posting)

#### SEO Optimization Flow
1. **Site Audit** → Comprehensive DCS scoring and issue identification
2. **Keyword Research** → AI-powered keyword discovery and analysis
3. **Rank Tracking** → Position monitoring with competitor analysis
4. **Content Optimization** → AI-driven recommendations and improvements
5. **Performance Monitoring** → Ongoing tracking and alerts

## 4. Credit System Architecture

### 4.1 Credit Economy Model
```python
# Credit Value: 1 credit = $0.10 USD
CREDIT_VALUE_USD = 0.10

CREDIT_PACKS = {
    "pack_100": {"price_usd": 10.00, "credits": 100, "bonus": 0},      # $10 for 100 credits
    "pack_500": {"price_usd": 50.00, "credits": 500, "bonus": 50},     # $50 for 500+50 credits  
    "pack_1000": {"price_usd": 100.00, "credits": 1000, "bonus": 200}, # $100 for 1000+200 credits
    "pack_5000": {"price_usd": 500.00, "credits": 5000, "bonus": 1500} # $500 for 5000+1500 credits
}

WELCOME_CREDITS = 500  # Awarded upon email verification
SUPPORTED_PAYMENT_GATEWAYS = ["razorpay", "paypal"]
```

### 4.2 Credit Management System

#### Append-Only Ledger Pattern
- All credit transactions recorded in immutable ledger
- Complete audit trail for financial compliance
- Transaction types: purchase, consumption, refund, bonus, adjustment

#### Atomic Reservation System
- Credit reservation before expensive operations
- Commit/refund pattern for transaction integrity
- TTL-based reservation expiry to prevent deadlocks
- Idempotency keys for duplicate prevention

#### Real-Time Balance Updates
- Live credit balance via SSE events
- Budget-aware operation execution
- Cost estimation before operation start
- Transparent pricing with no hidden fees

## 5. Real-Time Communication (SSE)

### 5.1 Event Architecture
Server-Sent Events provide real-time updates across the application with comprehensive event types and privacy-first design.

#### Core Event Types
- **Scan Events**: `SCAN_STARTED`, `STAGE_CHANGED`, `SCAN_PROGRESS`, `SCAN_COMPLETED`
- **Budget Events**: `BUDGET_UPDATED`, `CREDIT_RESERVED`, `CREDIT_COMMITTED`
- **Cache Events**: `CACHE_HIT`, `CACHE_MISS`, `DATA_REFRESHED`
- **System Events**: `HEARTBEAT`, `ERROR`, `NOTIFICATION`

#### Privacy & Security
- No vendor names or API parameters in event payloads
- Correlation IDs for distributed tracing
- Fallback activation notifications for transparency

## 6. API Resilience & Fallback Strategy

### 6.1 Multi-Tier Fallback Architecture
The platform implements a comprehensive fallback strategy to ensure continuous service delivery even when external APIs (DataForSEO, SERP APIs) are unavailable.

#### Fallback Hierarchy
1. **Primary**: DataForSEO APIs with health monitoring
2. **Secondary**: Alternative APIs (Ahrefs, SEMrush, Moz)
3. **Tertiary**: Web scraping + cached data reuse
4. **Quaternary**: ML-based estimation and calculated metrics

#### DCS Score Resilience
- Dynamic weight adjustment based on available data sources
- Confidence scoring (20-100%) for each metric component
- Graceful degradation with transparent user communication
- Partial credit refunds for degraded service quality

#### Circuit Breaker Pattern
- API health monitoring with exponential backoff
- Automatic failover to alternative data sources
- Recovery detection and service restoration
- Cost-aware fallback selection and optimization
- User/project-scoped event filtering
- Automatic connection health monitoring

### 5.2 Connection Management
- Heartbeat mechanism for connection validation
- Automatic reconnection with exponential backoff
- Event replay for missed messages during disconnection
- Graceful degradation when SSE unavailable

## 6. Scoring Systems

### 6.1 DCS (Domain Credibility Score)
Comprehensive site audit scoring system evaluating technical SEO health across multiple dimensions.

#### Scoring Pillars
- **Technical SEO** (30%): Core Web Vitals, crawlability, indexability
- **Content Quality** (25%): Relevance, depth, freshness, structure
- **User Experience** (20%): Mobile-friendliness, accessibility, navigation
- **Authority Signals** (15%): Backlinks, domain authority, trust signals
- **Performance** (10%): Page speed, optimization, resource efficiency

#### Implementation
- YAML-based rule configuration for flexibility
- Weighted scoring with configurable thresholds
- Historical trend analysis and improvement tracking
- Actionable recommendations with priority scoring

### 6.2 ACS (AI Content Score)
AI-powered content quality assessment providing real-time feedback during content creation.

#### Scoring Dimensions
- **SEO Optimization** (40%): Keyword usage, meta tags, semantic relevance
- **Readability & UX** (30%): Clarity, tone, grammar, structure
- **Structure & Format** (20%): Headings, lists, formatting, organization
- **Engagement Potential** (10%): CTAs, media usage, interaction elements

#### AI Analysis Process
1. Content parsing and structure analysis
2. Semantic analysis using NLP models
3. SEO optimization assessment
4. Readability and engagement scoring
5. Weighted final score calculation (0-100)

## 7. Data Architecture & Project Memory

### 7.1 Multi-Tier Data Storage

#### Storage Tiers
- **Hot Tier**: Frequently accessed data (Redis cache)
- **Warm Tier**: Recent project data (PostgreSQL primary)
- **Cold Tier**: Historical data (compressed storage)
- **Archive Tier**: Long-term retention (cloud storage)

#### Data Banks System
- **Global Raw Bank**: Cross-project data reuse (SERP, competitor data)
- **Project-Specific Bank**: Scoped data with access controls
- **Scan Artifact Manifests**: Checksums and integrity verification
- **TTL Policies**: Automatic cleanup and cost optimization

### 7.2 Project Memory Service
Context-aware intelligence layer providing AI with project-specific knowledge.

#### Data Sources
- Scan results and technical audits
- Content briefs and generated drafts
- Keyword rankings and competitor analysis
- User goals and brand guidelines
- Historical performance data

#### Storage & Retrieval
- **Structured Summaries**: JSON objects in Redis for quick access
- **Vector Embeddings**: Semantic search using pgvector
- **Contextual Search**: AI-powered information retrieval
- **Privacy Partitioning**: Strict project-level data isolation

## 8. AI Integration & Content Generation

### 8.1 AI Model Integration
- **Google Vertex AI**: Primary AI processing and analysis
- **Imagen 2**: Visual content and creative asset generation
- **OpenAI GPT**: Natural language processing and content creation
- **Custom Fine-tuning**: Domain-specific model optimization

### 8.2 Content Generation Pipeline

#### AI Writer Studio
Three-panel interface for intelligent content creation:
- **Left Panel**: Brief, research, and context
- **Center Panel**: Content editor with real-time scoring
- **Right Panel**: AI assistant with suggestions and optimization

#### Content Workflows
1. **Strategy Generation**: AI-powered content planning and calendar
2. **Brief Creation**: Structured outlines with SEO optimization
3. **Content Writing**: AI-assisted writing with brand voice compliance
4. **Asset Generation**: Automated visuals, infographics, and media
5. **Multi-format Export**: Adaptation for different channels and platforms

### 8.3 LLM.txt Generation
Automated generation of LLM-optimized content for AI search visibility.

#### Process
1. **Content Analysis**: Extract key entities and concepts
2. **Structure Optimization**: Format for LLM consumption
3. **Fact Verification**: Cross-reference with authoritative sources
4. **Schema Integration**: Structured data markup
5. **Continuous Updates**: Refresh based on content changes

## 9. Security & Compliance

### 9.1 Role-Based Access Control (RBAC)
Comprehensive permission system with hierarchical roles and granular access controls.

#### Core Components
- **Hierarchical Roles**: Admin, Manager, User with inheritance
- **Granular Permissions**: Resource-level access control
- **Audit Logging**: Complete action trail for compliance
- **Session Management**: Secure token handling and expiry

### 9.2 Data Privacy & GDPR Compliance
Full implementation of privacy regulations with automated compliance workflows.

#### Privacy Features
- **Data Subject Rights**: Access, erasure, portability, rectification
- **Consent Management**: Granular consent tracking and withdrawal
- **Data Retention**: Automated policies with cleanup schedules
- **Privacy Impact Assessments**: Risk evaluation and mitigation
- **Breach Management**: Incident response and regulatory reporting

### 9.3 Security Monitoring
Real-time threat detection and incident response capabilities.

#### Security Features
- **Failed Login Tracking**: Brute force detection and account lockout
- **Audit Trails**: Comprehensive logging of sensitive operations
- **Threat Detection**: Anomaly detection and alerting
- **Vulnerability Management**: Automated security updates and patches

## 10. Admin & System Management

### 10.1 Admin Dashboard
Comprehensive system administration interface for platform management.

#### Key Features
- **System Health Monitoring**: Real-time performance metrics
- **User Management**: Account administration and role assignment
- **Security Analytics**: Threat detection and incident response
- **Performance Optimization**: Resource allocation and scaling

### 10.2 System Analytics
Deep insights into platform usage, performance, and business metrics.

#### Analytics Categories
- **Performance Metrics**: Response times, throughput, error rates
- **User Analytics**: Feature adoption, engagement patterns, retention
- **Business Intelligence**: Revenue metrics, growth analysis, forecasting
- **Operational Insights**: Resource utilization, capacity planning

## 11. Development & Deployment

### 11.1 Docker-First Development
Complete containerized development environment with hot reloading and mock services.

#### Development Stack
- **Backend**: FastAPI with auto-reload
- **Frontend**: Next.js with hot module replacement
- **Database**: PostgreSQL with pgvector extension
- **Cache**: Redis for sessions and caching
- **Email**: MailHog for email testing
- **Mock Services**: External API simulation

### 11.2 Production Deployment
Cloud-native deployment with scalability and reliability features.

#### Production Features
- **Container Orchestration**: Kubernetes deployment
- **Load Balancing**: Multi-instance scaling
- **Database Clustering**: High availability PostgreSQL
- **CDN Integration**: Global content delivery
- **Monitoring**: Comprehensive observability stack

## 12. Future Roadmap

### 12.1 Planned Enhancements
- **Advanced AI Models**: Integration of latest language models
- **Enhanced Analytics**: Predictive analytics and forecasting
- **API Ecosystem**: Third-party integrations and marketplace
- **Mobile Applications**: Native mobile app development
- **Enterprise Features**: Multi-user collaboration and team management

### 12.2 Scalability Considerations
- **Microservices Evolution**: Service decomposition for scale
- **Global Deployment**: Multi-region infrastructure
- **Performance Optimization**: Advanced caching and CDN strategies
- **AI Model Optimization**: Custom model training and fine-tuning

---

This comprehensive overview provides the foundation for understanding the Martech Engine's architecture, capabilities, and strategic direction. The platform represents a sophisticated integration of AI technology, marketing automation, and user-centric design principles.
