# Martech Engine - Master Architecture Map

This document serves as the single source of truth for all planned features and capabilities across the Martech Engine platform. Organized by module as defined in the sitemap, it includes references to original documentation, key features, workflows, and cross-module relationships.

## Table of Contents
- [Authentication & User Management](#authentication--user-management)
- [Projects & Domain Management](#projects--domain-management)
- [DCS & ACS (Domain & Content Scoring)](#dcs--acs-domain--content-scoring)
- [SEO Toolkit](#seo-toolkit)
- [Content Toolkit](#content-toolkit)
- [Market Research](#market-research)
- [Social & Ads](#social--ads)
- [AI Workspace](#ai-workspace)
- [Reporting](#reporting)
- [Admin](#admin)
- [Settings](#settings)

---

## Authentication & User Management

**Reference Docs:** `04_AUTHENTICATION_AND_USER_MANAGEMENT.md`

### Key Planned Features
- **Registration Flow**: Email verification, welcome credits (500), domain validation
- **Login System**: JWT authentication, failed login tracking, exponential backoff lockout
- **Password Management**: Secure hashing (bcrypt), password reset with tokens, change password
- **Email Verification**: Secure token system, rate limiting, welcome credit grants
- **User Profile**: Basic profile management, avatar support, account status tracking
- **Security Monitoring**: Failed login tracking, account lockouts, audit logging

### Backend Logic
- User registration with credit account creation
- Email verification tokens with expiration
- JWT-based authentication with refresh tokens
- Password hashing and validation
- Failed login counters with lockout policy
- Rate limiting for verification emails

### Frontend/UI Pages
- Registration form with validation
- Login form with error handling
- Email verification page with success/error states
- Password reset flow
- Profile management page

### APIs
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/verify-email/{token}` - Email verification
- `POST /api/v1/auth/forgot-password` - Password reset request
- `POST /api/v1/auth/reset-password` - Password reset
- `GET /api/v1/auth/profile` - Get user profile
- `PUT /api/v1/auth/profile` - Update user profile

### DB Tables
- `users` - Core user information
- `verification_tokens` - Email verification tokens
- `password_reset_tokens` - Password reset tokens
- `credit_accounts` - User credit balances

### Important Workflows
1. **Onboarding Flow**: Registration → Email verification → Welcome credits → First project setup
2. **Login Flow**: Email/password → JWT token → Redirect based on verification status
3. **Password Reset**: Email request → Secure token → Password update
4. **Security Lockout**: Failed attempts → Exponential backoff → Admin unlock

---

## Projects & Domain Management

**Reference Docs:** `05_PROJECT_MANAGEMENT_SYSTEM.md`

### Key Planned Features
- **Project Creation**: Guided wizard for basics, mandatory primary domain, optional competitors, integrations
- **Multi-Domain Support**: One primary domain (required) + up to four competitor domains (optional) per project
- **Domain Validation**: Multi-layer validation (format, DNS, HTTP, SSL, content) with per-domain rules
- **Project Settings**: Custom configuration per project with domain-scoped integrations (GSC/GA)
- **Project Management**: CRUD operations, status tracking, scan history, domain lifecycle events
- **Domain Verification**: File upload, DNS record, meta tag validation methods for primary domains

### Backend Logic
- `ProjectService` enforcing project limits (10 per user) and delegating domain ops to `ProjectDomainService`
- `ProjectDomainService` managing primary/competitor domains, ordering, integration metadata
- `DomainValidationService` operating on domain IDs with domain-type specific validation flows
- `ProjectContextService` caching/broadcasting domain context to scans, rank tracker, AI tooling, reporting
- Project ownership verification and domain lifecycle event logging (`project_events`)
- `ProjectEvent` records emitted for `DOMAIN_ADDED`, `DOMAIN_PROMOTED`, `DOMAIN_DEMOTED`, `DOMAIN_REMOVED`, and `DOMAIN_VALIDATION_UPDATED`; consumers include notifications, SSE streams, and audit views
- Project statistics aggregation (scans, last audit) using new domain references

#### Domain Uniqueness & Assignment Rules
- Domains (primary and competitors) are assigned to projects, not users.
- Primary domain is required per project at creation time.
- A user may have multiple projects that use the same primary domain. There is no user-wide uniqueness constraint on `projects.primary_domain`.
- Uniqueness is enforced at the project-level only for the domain list: `project_domains` has a unique constraint on `(project_id, domain)`.
- Competitor domains are limited to a maximum of 4 per project.
- Promoting a domain to primary updates the project’s denormalized fields (`projects.primary_domain`, `projects.primary_domain_id`) and demotes the previous primary to a competitor within the same project.

### Frontend/UI Pages
- Projects list with grid/card view
- Project creation wizard with domain + competitor steps (primary domain required)
- Project dashboard snapshot highlighting primary/competitor domains and validation state
- Domain management console (primary + competitor list, validation badges, integration chips)
- Project settings page with backend sync controls

### APIs
- `POST /api/v1/projects/` - Create project
- `GET /api/v1/projects/` - List user projects
- `GET /api/v1/projects/{project_id}` - Get project details
- `GET /api/v1/projects/{project_id}/domains` - List primary and competitor domains
- `POST /api/v1/projects/{project_id}/domains` - Add domain (primary or competitor)
- `PATCH /api/v1/projects/{project_id}/domains/{domain_id}` - Update/promote domain
- `DELETE /api/v1/projects/{project_id}/domains/{domain_id}` - Remove domain
- `POST /api/v1/projects/{project_id}/domains/{domain_id}/validate` - Start domain validation
- `GET /api/v1/projects/{project_id}/competitors/suggestions` - AI suggested competitor domains

### DB Tables
- `projects` - Project information, `primary_domain_id`, denormalized `primary_domain`
- `project_domains` - Primary and competitor domain records, validation state, integrations JSON
- `domain_validation_results` - Validation results and history per domain
- `project_events` - Domain lifecycle and integration change logs

### Important Workflows
1. **Project Creation**: Wizard steps (basics → primary domain [required] → competitors [optional] → integrations) → Project creation → Primary domain validation queued
2. **Domain Management**: Add/update domains → Validation per domain type → SSE updates → Propagation via `ProjectContextService`
3. **Project Automation**: Project selection → Dashboard navigation → Downstream modules auto-consume the project’s primary domain by default (scans, rank tracker, reporting, content audit). Competitor domains are used only in competitor features (Competitors, Link Intersect, Competitive Benchmarking).
4. **Competitor Suggestions**: Request AI suggestions → Curate list → Push to Market Research/Rank Tracker contexts

---

## DCS & ACS (Domain & Content Scoring)

**Reference Docs:** `08_DCS_SCORING_ENGINE.md`, `08.1_AI_CONTENT_SCORE_CALCULATION.md`

### Key Planned Features
- **DCS (Domain Credibility Score)**: Technical SEO, content quality, user experience, authority signals
- **ACS (AI Content Score)**: SEO optimization, readability, structure, engagement potential
- **Real-time Scoring**: Live feedback during content creation
- **Scoring Rules**: YAML-based declarative configuration
- **Historical Tracking**: Trend analysis and improvement tracking
- **Actionable Insights**: Recommendations based on scores

### Backend Logic
- Declarative rule engine with YAML configuration
- AI-powered content analysis using Vertex AI
- Multi-dimensional scoring calculations
- Rule-based analyzers (PageSpeed, Core Web Vitals, etc.)
- Score normalization and weighting

### Frontend/UI Pages
- DCS score display with category breakdown *(frontend refresh deferred pending UI/UX workshop)*
- Scan progress tracking with SSE
- ACS readiness dashboards (overview + recommendations)
- Score history and trends
- Recommendations dashboard

### APIs (Backend implemented)
- `POST /api/v1/dcs-acs/projects/{project_id}/scans` – Initiate scan (returns `scan_id`)
- `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/status` – Current stage/progress
- `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/overview` – Aggregated ACS score/readiness
- `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/recommendations` – Prioritized ACS actions
- `POST /api/v1/dcs-acs/projects/{project_id}/llm-txt/generate` – Draft `llm.txt` policy via Vertex/local LLM
- `POST /api/v1/dcs-acs/projects/{project_id}/bot-logs/parse` – Parse AI bot access logs

### DB Tables
- `scan_results` - Scan results and scores
- `scan_subtasks` - Subtask tracking for orchestration

### Important Workflows
1. **Site Audit Flow**: Scan initiation → Subtask execution (Celery) → Aggregation (TTL-aware) → Final scoring → SSE updates
2. **AI Enrichment & ACS Flow**: AI enrichment + LLM readiness rubric via Vertex/local LLM → ACS overview/recommendations persisted as artifacts
3. **Discoverability Flow**: AI citation discovery + optional bot log analysis → Aggregation metrics (`schema_coverage`, `content_clusters`, `e_e_a_t`, `faq_recommendations`)
4. **Score Tracking**: Historical scan results stored in `scan_results` with metrics JSON for reporting/UI

### Canonical Orchestration Model
- DB‑backed 7‑stage state machine (`ScanStage`: queued → reserving_credits → running_subtasks → aggregating → ai_enrichment → scoring → completed|failed|canceled) with models in `backend/app/models/scan_orchestration.py`.
- Orchestration service (`backend/app/services/scan_orchestration_service.py`) now includes `_start_eligible_subtasks()` dispatching Celery tasks plus AI subtasks (`AI_CITATION_DISCOVERY`, `AI_READINESS_AUDIT`).
- Execution uses Celery workers; API returns immediately with `scan_id` while workers handle crawl/PSI/ACS.
- Unified SSE pipeline via `backend/app/services/scans_events.py` + `backend/app/core/sse_manager.py` emitting `SCAN_CREATED`, `STAGE_CHANGED`, `BATCH_PROGRESS`, `AI_RESPONSE_READY`, `SCAN_COMPLETED`, etc.
- Idempotent orchestration: duplicate `(project_id, scan_type, target_url)` reuses non-terminal orchestration.
- Credits: budget reservations via `credit_service`; commits/refunds tracked and broadcast through budget events.
- Feature flags: `USE_ASYNC_CRAWLER`, `VISITED_DEDUPE_TTL_SECONDS`, `USE_VERTEX_AI_ENRICHMENT`, `USE_LOCAL_LLM`, `USE_RAG_API`.

### 2025 Phased Improvement Plan (DCS/ACS & ACS Citation Score)
- Reference docs: `docs/project-improvement.md` §10, `docs/DCS-ACS improvement.md`.
- **Phase 1 – Backend quick wins (✅)**
  - PSI sampling + `stale_ok` reuse (`backend/app/worker/aggregation.py`, `backend/app/services/gateway_service.py`).
  - Batch crawl persistence with SQLAlchemy `ON CONFLICT` + unified SSE (`backend/app/worker/crawl.py`, `backend/app/services/scans_events.py`).
  - Provider failure handling with circuit breaker + stale cache fallback (`backend/app/services/circuit_breaker.py`, `backend/app/services/gateway_service.py`).
- **Phase 2 – Orchestration + async crawl modernization (✅)**
  - `_start_eligible_subtasks()` dispatches crawl/PSI tasks and stubs future ones (`backend/app/services/scan_orchestration_service.py`).
  - Async crawl adapter behind `USE_ASYNC_CRAWLER` with per-host concurrency and visited-set dedupe (`backend/app/services/adapters/crawl_async_adapter.py`, `backend/app/services/visited_set.py`).
  - Aggregation TTL gating and content clustering via Vertex/local embeddings (`backend/app/worker/aggregation.py`).
- **Phase 3 – ACS expansion (AI Citation Score) (backend complete)**
  - ACS subtasks (`AI_CITATION_DISCOVERY`, `AI_READINESS_AUDIT`) with adapters (`ai_citations`, `ai_botlogs`).
  - New `/dcs-acs` endpoints for overview, recommendations, llm.txt generator, bot logs; artifacts persisted via `scan_crud.create_artifact`.
  - Aggregation adds `schema_coverage`, `e_e_a_t`, `faq_recommendations` metrics; AI enrichment supports local LLM parity.

### Cross-Module Relationships
- Integrates with **SEO Toolkit** for technical recommendations
- Feeds into **Content Toolkit** for optimization suggestions
- Used by **Reporting** for performance metrics

---

## SEO Toolkit

**Reference Docs:** `10_SEO_TOOLKIT_FEATURES.md`

### Key Planned Features
- **Rank Tracker**: Keyword position monitoring, ranking history, competitor tracking
- **Keyword Research**: Search volume, difficulty, opportunity identification
- **Site Audit**: Comprehensive technical SEO analysis
- **Backlinks Analysis**: Link profile assessment, outreach opportunities
- **Performance Hub**: Core Web Vitals monitoring, optimization recommendations
- **Link Building**: Backlink intersect, outreach assistant, disavow management
- **Local SEO**: Geographic keyword tracking and local search optimization
- **Link Intersect**: Find sites linking to competitors but not to you
- **Outreach**: AI-powered personalized outreach email generation

### Backend Logic
- SERP API integration with caching
- Keyword metrics calculation
- Backlink data aggregation
- Performance data collection
- Historical tracking and trends

### Frontend/UI Pages
- Rank tracker dashboard with charts
- Keyword research interface
- Backlinks analysis table
- Performance hub with metrics
- Link building workspace
- Local SEO geographic tracking
- Link intersect analysis tool
- Outreach email assistant

### APIs
- `POST /api/v1/seo-toolkit/rank-tracker/projects/{project_id}/keywords` - Add tracked keyword
- `GET /api/v1/seo-toolkit/rank-tracker/projects/{project_id}/keywords` - Get tracked keywords
- `GET /api/v1/seo-toolkit/rank-tracker/projects/{project_id}/rankings` - Get ranking history
- `POST /api/v1/seo-toolkit/rank-tracker/projects/{project_id}/refresh-rankings` - Refresh rankings
- `GET /api/v1/seo-toolkit/local-seo/projects/{project_id}/keywords` - Get local keyword rankings
- `GET /api/v1/seo-toolkit/link-intersect/projects/{project_id}/opportunities` - Get link intersect opportunities
- `POST /api/v1/seo-toolkit/outreach/generate` - Generate outreach emails

### DB Tables
- `tracked_keywords` - Keywords being monitored
- `keyword_rankings` - Historical ranking data
- `backlink_data` - Backlink information

### Important Workflows
1. **Keyword Tracking**: Add keywords → SERP monitoring → Ranking updates → Trend analysis
2. **Site Audit**: Technical checks → Issue identification → Recommendations → Action items
3. **Backlink Analysis**: Data collection → Profile assessment → Outreach opportunities
4. **Local SEO**: Geographic targeting → Local keyword tracking → Location optimization
5. **Link Building**: Competitor analysis → Link intersect → Outreach campaign → Relationship building

### Cross-Module Relationships
- Uses **DCS & ACS** scoring for technical recommendations
- Integrates with **Content Toolkit** for optimization suggestions
- Feeds **Reporting** with SEO metrics

---

## Content Toolkit

**Reference Docs:** `11_CONTENT_TOOLKIT.md`

### Key Planned Features
- **AI Writer Studio**: Three-panel interface with real-time scoring
- **Content Planner**: Calendar-based planning, AI suggestions
- **Content Audit**: Site content analysis, freshness tracking
- **Content Repurpose**: Multi-format transformation for different channels
- **Asset Library**: Digital asset management with brand compliance
- **Live Research**: SERP, GSC, PSI integration for context
- **Content Benchmarking**: Competitor content comparison using crawl data + Vertex AI
- **Content Freshness Tracker**: AI-powered content decay detection and refresh recommendations

### Backend Logic
- AI-powered content generation using Vertex AI
- Content analysis and scoring
- Multi-format export capabilities
- Brand voice compliance checking
- Project memory integration

### Frontend/UI Pages
- AI Writer Studio with three-panel layout
- Content planner calendar
- Content audit dashboard
- Content repurpose interface
- Asset library with grid/list views
- Content benchmarking comparison tool
- Content freshness tracking dashboard

### APIs
- `POST /api/v1/content-toolkit/projects/{project_id}/briefs` - Create content brief
- `POST /api/v1/content-toolkit/briefs/{brief_id}/generate-outline` - Generate outline
- `POST /api/v1/content-toolkit/briefs/{brief_id}/drafts` - Create content draft
- `POST /api/v1/content-toolkit/drafts/{draft_id}/analyze` - Analyze draft
- `POST /api/v1/content-toolkit/projects/{project_id}/benchmark` - Benchmark against competitors
- `GET /api/v1/content-toolkit/projects/{project_id}/freshness` - Get content freshness analysis

### DB Tables
- `content_briefs` - Content planning and requirements
- `content_drafts` - Draft content with versions
- `content_assets` - Generated assets and media

### Important Workflows
1. **Content Creation**: Brief creation → Outline generation → Draft writing → Analysis → Publishing
2. **Content Planning**: Strategy generation → Calendar scheduling → Brief creation → Assignment
3. **Content Optimization**: Audit analysis → Gap identification → Repurpose suggestions
4. **Content Benchmarking**: Competitor selection → Content comparison → Performance gap analysis
5. **Freshness Tracking**: Content inventory → Decay detection → Refresh recommendations

### Cross-Module Relationships
- Uses **ACS** for content scoring and recommendations
- Integrates with **AI Workspace** for strategy generation
- Connects to **Social & Ads** for content repurposing

---

## Market Research

**Reference Docs:** `14_MARKET_RESEARCH_TOOLS.md`

### Key Planned Features
- **Competitor Analysis**: Technical, content, SERP, backlink analysis
- **AI Market Explorer**: Market size, trends, demographics
- **Competitive Intelligence**: Visual competitor mapping, gap analysis
- **Market Size Estimation**: AI-powered market analysis
- **Trend Analysis**: Search trends, market opportunities
- **Competitor Benchmarking**: Performance comparison and insights
- **Competitors**: Rankings-only competitor view for position tracking

### Backend Logic
- Competitor data aggregation and analysis
- Market intelligence gathering
- AI-powered insights generation
- Competitive landscape mapping
- Market trend identification

### Frontend/UI Pages
- Competitor analysis dashboard
- Market explorer interface
- Competitive intelligence reports
- Market analysis visualizations
- Competitors rankings-only view

### APIs
- `POST /api/v1/market-research/projects/{project_id}/competitor-analysis` - Analyze competitors
- `GET /api/v1/market-research/projects/{project_id}/competitors` - Get tracked competitors
- `POST /api/v1/market-research/projects/{project_id}/market-explorer` - Explore market
- `GET /api/v1/market-research/projects/{project_id}/competitor-snapshots` - Get snapshots
- `GET /api/v1/market-research/projects/{project_id}/competitor-rankings` - Get competitor rankings

### DB Tables
- `competitors` - Tracked competitor information
- `competitor_analysis` - Analysis results and snapshots
- `market_reports` - Market analysis reports

### Important Workflows
1. **Competitor Research**: Domain addition → Multi-layer analysis → Insights generation → Benchmarking
2. **Market Exploration**: Topic input → Intelligence gathering → Report generation → Visualizations
3. **Competitive Monitoring**: Regular snapshots → Trend analysis → Opportunity identification
4. **Competitor Tracking**: Rankings monitoring → Position changes → Competitive alerts

### Cross-Module Relationships
- Uses **DCS & ACS** for competitor scoring comparisons
- Integrates with **SEO Toolkit** for SERP performance analysis
- Feeds **AI Workspace** with competitive intelligence

---

## Social & Ads

**Reference Docs:** `13_CREATIVE_AND_SOCIAL_TOOLS.md`

### Key Planned Features
- **AI Creative Studio**: Google Imagen 2 integration, brand-compliant assets
- **Social Planner**: Calendar-based planning, AI content suggestions
- **Creative Generation**: Multi-format support, brand element integration
- **Campaign Management**: Multi-platform campaigns, asset generation
- **Asset Management**: Creative library with versioning
- **Platform Integration**: Facebook, Instagram, LinkedIn, Twitter, YouTube

### Backend Logic
- Google Imagen 2 API integration
- Brand guideline enforcement
- Multi-format creative generation
- Campaign scheduling and management
- Asset versioning and storage

### Frontend/UI Pages
- AI Creative Studio interface
- Social planner calendar
- Campaign management dashboard
- Asset library with previews

### APIs
- `POST /api/v1/social-ads/projects/{project_id}/creative/generate` - Generate creative
- `GET /api/v1/social-ads/projects/{project_id}/social-planner` - Get social calendar
- `POST /api/v1/social-ads/projects/{project_id}/social-planner/campaigns` - Create campaign
- `POST /api/v1/social-ads/campaigns/{campaign_id}/generate-assets` - Bulk generate assets

### DB Tables
- `social_campaigns` - Campaign information and settings
- `social_posts` - Scheduled social media posts
- `creative_assets` - Generated creative assets

### Important Workflows
1. **Creative Generation**: Brief input → AI generation → Brand application → Asset export
2. **Campaign Planning**: Campaign creation → Content scheduling → Asset generation → Publishing
3. **Asset Management**: Generation → Library storage → Campaign association → Usage tracking

### Cross-Module Relationships
- Uses **Content Toolkit** for content repurposing
- Integrates with **AI Workspace** for creative prompts
- Connects to **Reporting** for campaign performance

---

## AI Workspace

**Reference Docs:** `12_AI_WORKSPACE_AND_ASSISTANT.md`

### Key Planned Features
- **Global AI Assistant**: Context-aware chat, project memory integration
- **Strategy Generator**: Comprehensive SEO/content strategy creation
- **Prompt Library**: Custom prompt management and sharing
- **Project Memory**: Context-aware intelligence and learning
- **Conversational AI**: Natural language interaction with project data

### Backend Logic
- Project memory system with embeddings
- AI conversation management
- Strategy generation algorithms
- Prompt execution and optimization
- Context retrieval and relevance

### Frontend/UI Pages
- AI assistant chat interface
- Strategy generator wizard
- Prompt library management
- AI workspace dashboard

### APIs
- `POST /api/v1/ai-workspace/projects/{project_id}/strategy` - Generate strategy
- `WEBSOCKET /api/v1/ai-workspace/chat/{project_id}` - AI chat connection
- `GET /api/v1/ai-workspace/prompts` - Get user prompts
- `POST /api/v1/ai-workspace/prompts` - Create custom prompt

### DB Tables
- `ai_conversations` - AI chat conversations
- `ai_messages` - Individual chat messages
- `user_prompts` - Custom prompt library
- `embedding_chunks` - Vector embeddings for RAG

### Important Workflows
1. **Strategy Generation**: Goal input → Data gathering → AI analysis → Strategy output
2. **AI Chat**: Message input → Context retrieval → AI response → Action suggestions
3. **Prompt Management**: Prompt creation → Testing → Optimization → Library storage

### Cross-Module Relationships
- Provides AI capabilities to all other modules
- Uses **Project Memory** from **Content Toolkit**
- Feeds insights to **Reporting**

---

## Reporting

**Reference Docs:** `15_REPORTING_SYSTEM.md`

### Key Planned Features
- **Report Templates**: Pre-built templates for different report types
- **Custom Reports**: Configurable report generation
- **Scheduled Reports**: Automated report delivery
- **Export Options**: PDF, Excel, PowerPoint, JSON formats
- **Report Sharing**: Secure sharing and collaboration
- **Historical Reporting**: Trend analysis and historical data

### Backend Logic
- Template-based report generation
- Data aggregation and visualization
- Export format handling
- Scheduling system with cron-like functionality
- Report caching and optimization

### Frontend/UI Pages
- Report generator interface
- Report templates gallery
- Scheduled reports management
- Report viewer with export options

### APIs
- `POST /api/v1/reports/projects/{project_id}/generate` - Generate report
- `GET /api/v1/reports/projects/{project_id}/reports` - Get project reports
- `POST /api/v1/reports/projects/{project_id}/schedule` - Schedule report
- `GET /api/v1/reports/reports/{report_id}/export/{format}` - Export report

### DB Tables
- `reports` - Generated reports and metadata
- `report_schedules` - Scheduled report configurations
- `report_templates` - Report template definitions

### Important Workflows
1. **Report Generation**: Template selection → Data configuration → Generation → Export
2. **Scheduled Reports**: Schedule creation → Automated generation → Delivery → Archiving
3. **Report Management**: Generation → Viewing → Export → Sharing

### Cross-Module Relationships
- Aggregates data from all other modules
- Uses **DCS & ACS** scores for performance metrics
- Integrates with **SEO Toolkit** and **Content Toolkit** data

---

## Admin

**Reference Docs:** Various admin-related sections in multiple docs

### Key Planned Features
- **User Management**: User administration, role assignment, account control
- **Credit Management**: Credit allocation, transaction monitoring, pack management
- **System Monitoring**: Performance metrics, error tracking, health checks
- **Security Management**: Threat detection, incident response, security monitoring
- **System Settings**: Configuration management, feature flags, maintenance mode
- **Privacy & Compliance**: GDPR/CCPA compliance, data subject rights, regulatory management
- **System Analytics**: Deep system insights, performance monitoring, operational intelligence

### Backend Logic
- Administrative access control
- System health monitoring
- User and credit administration
- Security event tracking
- Configuration management

### Frontend/UI Pages
- Admin dashboard with system overview
- User management interface
- Credit operations panel
- Security monitoring dashboard
- System configuration panel
- Privacy & compliance management
- System analytics and performance monitoring

### APIs
- `GET /api/v1/admin/dashboard` - Admin dashboard data
- `GET /api/v1/admin/users` - User management
- `POST /api/v1/admin/users/{user_id}/credits` - Credit operations
- `GET /api/v1/admin/security` - Security monitoring
- `PUT /api/v1/admin/settings` - System configuration
- `GET /api/v1/admin/privacy` - Privacy & compliance management
- `GET /api/v1/admin/analytics` - System analytics and performance

### DB Tables
- `admin_users` - Administrative user accounts
- `system_settings` - Global system configuration
- `security_events` - Security event logging
- `privacy_requests` - GDPR/CCPA data subject requests
- `system_metrics` - Performance and analytics data
- `feature_flags` - Feature flag configuration

### Important Workflows
1. **User Administration**: User creation → Role assignment → Credit allocation → Monitoring
2. **System Management**: Health monitoring → Issue detection → Resolution → Reporting
3. **Security Oversight**: Event monitoring → Threat analysis → Response → Audit
4. **Privacy Compliance**: Request processing → Data subject rights → Regulatory reporting → Audit trails
5. **System Configuration**: Feature flags → System limits → Maintenance windows → Performance tuning

---

## Settings

**Reference Docs:** `17_SETTINGS_AND_PREFERENCES.md`

### Key Planned Features
- **User Preferences**: Theme, language, timezone, date format, currency
- **Notification Settings**: Email preferences, frequency, quiet hours
- **Security Settings**: Two-factor auth, session management, login history
- **Account Management**: Profile editing, password change, account deletion
- **Dashboard Customization**: Layout preferences, default views, compact mode
- **Google Search Console**: GSC integration and data connection
- **Google Analytics**: GA4 integration and analytics setup

### Backend Logic
- User preference storage and retrieval
- Notification preference management
- Security setting validation and enforcement
- Account management operations
- Preference validation and defaults

### Frontend/UI Pages
- Settings dashboard with tabbed interface
- Preferences panel with form controls
- Notifications configuration
- Security settings with session management
- Account management page
- Google Search Console connection setup
- Google Analytics integration configuration

### APIs
- `GET /api/v1/settings/preferences` - Get user preferences
- `PUT /api/v1/settings/preferences` - Update preferences
- `GET /api/v1/settings/notifications` - Get notification settings
- `PUT /api/v1/settings/notifications` - Update notifications
- `GET /api/v1/settings/security` - Get security settings
- `PUT /api/v1/settings/security` - Update security settings
- `POST /api/v1/settings/change-password` - Change password
- `DELETE /api/v1/settings/account` - Delete account
- `POST /api/v1/settings/integrations/gsc/connect` - Connect Google Search Console
- `POST /api/v1/settings/integrations/ga/connect` - Connect Google Analytics

### DB Tables
- `user_preferences` - User preference settings
- `notification_settings` - Notification preferences
- `security_settings` - Security configuration
- `integrations` - Third-party service integrations (GSC, GA, etc.)
- `integration_credentials` - Encrypted API credentials and tokens

### Important Workflows
1. **Preference Management**: Setting display → User modification → Validation → Storage
2. **Notification Configuration**: Preference selection → Backend storage → Email system integration
3. **Security Management**: Setting changes → Validation → Security enforcement
4. **Integration Setup**: OAuth flow → Credential storage → Data synchronization → Error handling

## Namespacing & Compatibility

To ensure a smooth launch while preserving existing clients, we maintain backward-compatible routes alongside canonical namespaces. New development should target the canonical routes; legacy routes remain functional behind a client toggle and will be deprecated later.

- Canonical route aliases:
  - DCS/ACS: `/api/v1/dcs-acs/*` for scan start, status, results, issue actions, and quick-audit.
  - Content Toolkit: `/api/v1/content-toolkit/*` for AI Writer Studio, Asset Library, Content Repurpose, Content Audit.
- Legacy routes kept for compatibility: existing `/ai-writer/*`, `/asset-library/*`, `/projects/{id}/...` paths remain active during transition.
- SSE: Single pipeline via `app/core/sse_manager.py` (privacy redaction, heartbeats). Legacy `/api/v1/sse/*` endpoints are deprecated but may be temporarily kept for clients that haven’t switched. All new publishers must use `sse_manager`.
- Evidence: Only short-TTL signed URLs with a hard cap of 300 seconds; no raw provider/storage URLs should be rendered in any module.

## Global Patterns and Components

### Evidence Drawer
- **Purpose**: Global component for displaying citations, sources, and artifacts across modules
- **Features**: 
  - Consistent behavior across Dashboard, DCS & ACS, AI Writer Studio, and Reporting
  - Source tracking with TTL metadata
  - Citations with timestamps and URLs
  - Artifact attachments with signed URLs
- **Implementation**: Single global component with module-specific adaptations

### Gateway & External Data
- **Purpose**: Unified entry point to call external providers with TTL caching, single-flight, rate limiting, and budget reservations.
- **HTTP API**: `POST /api/v1/gateway/providers/{provider}/{endpoint}`
  - Enforces provider/endpoint allowlist
  - Applies TTL reuse and cache headers (x-ttl-*)
  - Reserves/commits/refunds credits; emits budget SSE events
  - Never exposes raw storage URIs; artifacts are provided via signed URLs only

### Data Reuse Chips
- **Purpose**: TTL-based data reuse pattern for efficient API consumption
- **Features**:
  - Cache hit indicators with freshness badges
  - Force refresh toggles with cost estimation
  - Automatic cache invalidation based on TTL
  - Cross-module data sharing and reuse
- **Implementation**: Standardized chip components with consistent UX patterns

### Quick Actions
- **Purpose**: Context-aware action buttons throughout the interface
- **Features**:
  - Module-specific action suggestions
  - Credit cost estimation and display
  - One-click workflow initiation
  - Progressive disclosure of advanced options
- **Implementation**: Standardized action button patterns with consistent styling

---

## Cross-Module Dependencies and Integrations

### Core Infrastructure
- **Database**: PostgreSQL with pgvector, Redis for caching
- **AI Services**: Google Vertex AI, Imagen 2 for content generation
- **Payment**: Razorpay integration with webhook handling
- **Storage**: Google Cloud Storage with multi-tier caching
- **Communication**: Server-Sent Events for real-time updates

### Data Flow Patterns
1. **User Authentication** → **Project Creation** → **Domain Validation**
2. **Project Setup** → **DCS/ACS Scanning** → **Content/SEO Analysis**
3. **Analysis Results** → **AI Workspace Insights** → **Strategy Generation**
4. **Strategy Implementation** → **Content Creation** → **Social Publishing**
5. **Performance Monitoring** → **Competitor Analysis** → **Market Research**
6. **All Data** → **Reporting System** → **Dashboard Analytics**

### Credit Usage Patterns
- **Scan Operations**: 5-25 credits based on depth and complexity
- **Content Generation**: 2-15 credits based on AI processing
- **Creative Assets**: 3-5 credits per generated image/video
- **Strategy Generation**: 10 credits for comprehensive analysis
- **Market Research**: 8-15 credits for competitor/market analysis
- **Report Generation**: 2-12 credits based on complexity

### Real-Time Communication
- **SSE Events**: Scan progress, credit updates, notification delivery
- **WebSocket**: AI chat interactions, live collaboration
- **Background Jobs**: Long-running tasks with progress tracking

## RAG Engine Migration: LangChain + LangGraph

We are deprecating the legacy in-process RAG implementation embedded in `backend/app/services/project_memory_service.py` and migrating to a dedicated RAG engine built on LangChain (retrieval, tools, vector stores) and LangGraph (agentic orchestration). This change improves reliability, observability, and extensibility while preserving backward compatibility for existing API consumers.

- Architectural changes
  - Introduce a new internal service: `rag-api` (FastAPI), responsible for ingestion and retrieval.
  - Adopt `PGVector` as the canonical vector store, accessed via LangChain’s `PGVector` integration.
  - Standardize development embeddings to 768-dim (e.g., `nomic-embed-text`) to avoid dimension drift. Production can configure provider/dimension independently.
  - Keep existing `embedding_chunks` table intact for legacy compatibility; new RAG storage will use a dedicated table (`rag_documents`) managed by `rag-api`.

- Backward compatibility
  - A feature flag (e.g., `USE_RAG_API=true`) will route `ProjectMemoryService` calls to `rag-api`. The legacy code path remains available during the transition.
  - Canonical API surfaces (Content Toolkit, AI Workspace, etc.) remain unchanged; only the internal retrieval/ingestion plumbing is swapped.

- Multi-agent orchestration (Phase 2)
  - Retrieval Agent → Writer Agent → Fact-Check Agent pipeline implemented in LangGraph.
  - SSE events remain on the existing `sse_manager` channel for UI progress signals.

- Data model (new)
  - `rag_documents` (managed by `rag-api`): `id (uuid)`, `project_id (int)`, `source_id (text)`, `source_type (varchar)`, `title (text)`, `content (text)`, `metadata (jsonb)`, `chunk_index (int)`, `token_count (int)`, `embedding vector(768)`, timestamps.
  - Indexes: `(project_id, source_type)`, IVFFLAT on `embedding` with `vector_cosine_ops`.

- Migration approach
  1. Stand up `rag-api` alongside the existing backend.
  2. Implement `/ingest`, `/query`, `/status` endpoints with LangChain + PGVector.
  3. Behind a feature flag, route existing RAG calls to `rag-api`.
  4. Incrementally backfill legacy content into `rag_documents` if needed.
  5. Decommission the legacy path when adoption is complete.

This master architecture map provides a comprehensive overview of all planned features and their interrelationships. Each module is designed to work independently while contributing to the overall platform intelligence and user experience.
