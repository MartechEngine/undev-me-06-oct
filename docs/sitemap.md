Part I: Global Application UI
1. App Header
Purpose: Provides project context, quick access to core metrics, and essential user information.

Note: For technical documentation on error handling and monitoring, see:
- [Unified Error Handling](09_UNIFIED_ERROR_HANDLING.md)
- [Unified Monitoring and Observability](27_UNIFIED_MONITORING_AND_OBSERVABILITY.md)
Key Components:
Project Selector (Left): A searchable combobox displaying the current project's name. A click opens a dropdown with a search bar, a list of recent projects, and a "+ Create New Project" option which navigates to the Projects page.
Global Search (Center): A universal search box to quickly find pages, projects, keywords, and actions.
Credits & Top Up (Right): Displays the current credit balance (e.g., "Credits: 1,250"). A click opens a popover with a mini-ledger (last 5 transactions) and a prominent "Top Up Credits" CTA.
Theme Toggle (Right): Light/Dark (and system) theme switch.
Notifications (Right): Bell icon with unread badge. Opens a panel with a feed of recent events (e.g., "Site Audit for 'Project X' is complete," "Your keyword import has finished").
User Menu (Far Right): Avatar opens a dropdown with links to "Settings" and "Logout."
2. Global AI Assistant (Floating UI)
UI/UX: A persistent, floating icon at the bottom-right of the screen. Clicking it opens a vertical, slide-in chat panel on the right side of the viewport. This panel is accessible from anywhere in the app without losing the user's current context.
Purpose: A full conversational AI chat interface, grounded in your Project Memory. Users can ask questions, request analysis, and trigger actions. Example: While viewing the Site Audit, a user can open the chat and ask, "Draft a content brief to address the 'thin content' issues on my blog."
Part II: Sidebar Menu - Simple List
Dashboard
Projects
DCS & ACS
SEO Toolkit
Content Toolkit
Market Research
Social & Ads
AI Workspace
Reporting
Admin
Settings

## Settings

Page Title: Settings
Page: Tabbed Settings (single page with tabs; no subpages)
Purpose: Manage account, billing, security, integrations, project defaults, data & privacy, and support — all within one tabbed interface.
Tabs:
- Profile
  - Account information (name, email, contact)
  - Password and security settings
  - Notification preferences
- Billing & Credits (Razorpay)
  - Credit balance with mini-ledger and Top Up flow
  - Purchase credits (pay-as-you-go; $10/$50/$100 packs)
  - Receipts and transaction history
- Security
  - Passwords, 2FA, active sessions
- Integrations
  - Google Search Console, Google Analytics
  - Connection status, reconnect/disconnect confirmations
- System
  - Data & Privacy (export options, account deletion)
- Support
  - Help Center, documentation links, contact support, system status

Note: Project-level settings live under `Projects > [Project Name] Settings`. There is no global "Project Settings" in Settings.

Part III: Sidebar Menu - Detailed Page-by-Page Expansion
Dashboard
Sidebar Label: Dashboard
Page: Overview
Page Title: Project Dashboard
Purpose: The project's high-level command center. It provides an immediate, "at-a-glance" answer to the question: "What is the health of my project and what has changed recently?"
Key Components:
Header: Displays the Project Title and a global Date Range Selector (defaulting to the last 30 days). This applies to time-series widgets on this page; latest-scan components use their scan timestamp. Sections with dedicated ranges (e.g., Rank Tracker) can override locally.
Header (App-level): Persistent app header includes Project Selector, Global Search, Credits & Top Up, Theme Toggle, Notifications, and User Menu.
Primary CTAs: A prominent action bar with four main buttons: Run New Audit, Track New Keywords, Analyze Competitor, Create Content. These are the user's primary entry points into the platform's core toolkits.
Widget Grid (2x3 Layout): A series of data-rich cards that provide a snapshot of the project's performance.
Site Health Widget:
Content: Features twin gauges - large DCS Score (28.5/35) and prominent ACS Score (A+) with trend indicators. Below shows Critical/Warning/Recommended issue counts plus AI readiness metrics. Includes "Last audited: [Date]" with freshness badge and ACS last updated timestamp.
CTA: View Full Audit (navigates to /DCS & ACS Command Center/Audit Dashboard).
Quick Actions:
- Fix top 3 issues now (prefills bulk action with highest-impact issues; shows credit estimate)
- Generate LLM.txt from latest ACS gaps (prefilled with last scan facts; Data Reuse Chips if within TTL)
 - Create content brief for top gap (opens AI Writer Studio with prefilled outline seeded by DCS findings)
Recent Scans Widget:
Content: A list of the last 3-5 scans. Each list item shows the date, the scan type (Quick/Deep), and a status icon (Completed, In Progress, Failed). For scans in progress, a progress bar and an ETA in minutes are displayed.
CTA: View All Scans (navigates to /SEO Toolkit/Site Audit/History & Trends).
Quick Actions:
- Shortcut: Open Reporting > My Reports to export evidence bundles
Top Keywords Widget:
Content: A mini-table of the top 5 tracked keywords. Columns: Keyword | Current Position | Change (e.g., +2) | URL. Change is visualized with color-coded (green/red) trend arrows.
CTA: Go to Rank Tracker (navigates to /SEO Toolkit/Rank Tracker/Rankings).
Quick Actions:
 - Generate optimization brief for slipping keyword (opens AI Writer Studio with SERP snapshot + internal link suggestions; shows credit estimate)
- Add competitors for this keyword (prefill from SERP overlap; shows credit estimate if SERP refresh is needed)
Competitor Insights Widget:
Content: Enhanced bar chart comparing both DCS and ACS scores against top 3 competitors. Visual indicators show AI readiness gaps and opportunities. Includes alerts like "Competitor improved ACS score" or "Schema gap opportunity detected."
CTA: Analyze Competitors (navigates to /DCS & ACS Command Center/Competitive Snapshot).
{{ ... }}
Page Title: Local SEO
Page: Track keyword rankings at a specific geographic level.
Data Reuse Chips:
- Use last SERP snapshot within TTL for target keywords; toggle force-refresh
Quick Actions:
 - Generate optimization brief for a keyword or group (opens AI Writer Studio with SERP + internal links)
- Create FAQ schema from PAA for selected keyword set
- Identify quick wins (positions 5–15) → create briefs and schedule in Planner
Sub-menu: Link Building
Page Title: Backlinks
Page: A detailed, filterable list of all backlinks.
{{ ... }}
Page Title: Link Intersect
Page: Find sites that link to competitors but not to you.
Page Title: Outreach
Page: The workspace for the "AI Outreach Assistant" to generate personalized outreach email copy.
Quick Actions:
- Generate outreach email for selected domains (Persona + CTA prefilled)
- Create list for PR pitch based on topic cluster
- Export disavow candidates (low-quality/toxic patterns) with rationale
Data Reuse Chips: Use last crawl/backlinks import within TTL; show stale markers
Sub-menu: Performance Hub
Page Title: Performance Hub
Page: Core Web Vitals dashboard using existing PageSpeed data from DCS with trend analysis and recommendations.

DCS & ACS Command Center
Sidebar Label: DCS & ACS
Purpose: Central hub for Domain and Content Scoring with real-time progress, actionable insights, and evidence-first UX.
Pages:
Page Title: Audit Dashboard
Page: Orchestrate site scans and view progress by stage (queued → reserving_credits → running_subtasks → aggregating → ai_enrichment → scoring → completed/failed/canceled). Live SSE stream shows STAGE_CHANGED, SCAN_STARTED, SCAN_COMPLETED, BUDGET_UPDATED. Evidence Drawer integration with signed URLs (TTL ≤ 300s).
Quick Actions:
- Run Quick Audit (lightweight scan using cached data within TTL; shows credit estimate)
- Run Deep Audit (full scan with fresh external API pulls)
- Apply top recommendations (bulk action preview with credit estimates)
Page Title: Quick Audit
Page: Lightweight on-demand scan for a subset of rules. Reuses cached data via Data Reuse Chips; force-refresh toggles show credit deltas. Results render DCS score and category breakdown quickly.
Page Title: Issue Explorer
Page: Filterable table of issues from latest scans by pillar/severity/status. Integrates with Evidence Drawer (citations, artifacts via signed URLs). Bulk actions available with previews and credit estimates.
Page Title: Competitive Snapshot
Page: Compare DCS/ACS with top competitors; highlight readiness gaps and schema coverage. Links to SEO Toolkit > Rank Tracker > Competitors for longitudinal tracking.
Tech Notes:
- SSE: Single pipeline via core `sse_manager` (privacy redaction, heartbeats). Legacy `/api/v1/sse/*` endpoints remain for compatibility but are deprecated.
- Routes: Canonical aliases under `/api/v1/dcs-acs/*` (scan, status, results, quick-audit); legacy routes maintained behind a client toggle.
- Evidence: Only short‑TTL signed URLs (≤ 300s); no raw provider/storage URLs displayed.
- Vertex AI: Gemini 1.5 Pro for deep scoring prompts; 1.5 Flash for summaries/aux tasks.

Part IV: Sidebar Menu - Detailed Page-by-Page Expansion (Continued)
Content Toolkit
Sidebar Label: Content Toolkit
Purpose: The industry's most intelligent, end-to-end content workflow. This is where data-driven strategy is transformed into high-performance content.
Page: Content Planner
Page Title: Content Planner & Strategy
Purpose: To provide a strategic, data-driven content calendar and a workspace for high-level content planning.
{{ ... }}
Key Components:
Header: Shortcut: Open AI Strategy Generator (links to AI Workspace). Users can launch strategy planning from here without duplicating the tool.
Note: This is only a deep-link to AI Workspace; no duplicate tool logic lives here.
Main View: A visual calendar that can be toggled between Monthly and Quarterly views.
Content Cards: Each item on the calendar is a card representing a piece of content. The card displays the Title, Content Type (e.g., Blog Post, Social Campaign), Status (color-coded: Idea, In Progress, Published), and the Assigned To avatar.
Unscheduled Ideas Panel: A sidebar containing a list of AI-suggested and manually added content ideas that have not yet been placed on the calendar.
User Flow: A user can drag an "Unscheduled Idea" onto the calendar to schedule it. Clicking a content card opens a detail drawer with the full content brief and a CTA to Open in AI Writer Studio.
Quick Actions:
- Turn idea → Draft (opens AI Writer Studio with outline + citations)
- Auto-generate Social Pack for scheduled item (LI/X/IG captions)
- Recommend internal links for this brief (uses Project Memory)
Page: AI Writer Studio
Page Title: AI Writer Studio
Purpose: To create and optimize long-form content, grounded in your unique Project Memory.
Key Components: A three-panel layout.
Left Panel (Brief & Research): Displays the full content brief, target keyword, and a "Research" tab where the AI has pulled in relevant facts, stats, and links from your Project Memory.
Center Panel (Editor): A full-featured text editor where the user writes.
Right Panel (AI Assistant): A real-time assistant providing a live Content Score (based on DCS principles), SEO suggestions (keyword density, internal links), a "Brand Voice" compliance checker, and a plagiarism checker.
Generate Illustrations: One-click hero/section images based on the content brief and SERP intent; optional style lock for series cohesion.
Live Research Tabs (RAG + TTL): Facts (Project Memory), SERP Snapshot (headings/PAA/snippets), GSC topic signals (queries/CTR deltas), PSI/UX clues, Competitor evidence. Each item shows source, timestamp, TTL badge, and "Insert as citation".
Prompt Macros (Evidence Chips): `{{top_issues}}`, `{{serp_snapshot_date}}`, `{{page_lcp_ms}}`, `{{brand_terms}}`, `{{competitor_angles}}` render as chips with hover provenance.
Smart Outline & Claims: Outline suggestions from SERP gaps + brand POV. Per-section Claims Checklist and Citations Coverage meter.
Cite-as-you-write: Auto-insert footnotes or bracketed IDs mapping to selected Fact Cards. Compliance mode blocks unverifiable claims.
Entity Linker: Ensures key entities appear with contextual definitions and suggests internal links.
Internal Linking Recommender: Suggests best in-network pages and anchors from Project Memory; one-click insert.
Topic Graph: Visualizes coverage; suggests missing sections/entities.
Outputs & Handoff: Evidence appendix (citations with timestamps/URLs), Schema.org (Article/BlogPosting JSON-LD), versioning, and "Recreate with same params" for deterministic reruns.
Quick Actions:
- Generate outline from last SERP snapshot (Data Reuse Chips)
- Insert internal links from top 5 relevant pages (auto-suggest)
- Create OG/cover via Creative Studio preset from brief
Page: Content Audit
Purpose: To programmatically analyze every page on your site and suggest actions to improve your content portfolio.
Key Components:
Summary Cards: Total Pages Analyzed | Pages to Refresh | Pages to Merge | Pages to Delete.
Main Table: A table of all content pages with columns for URL | GSC Traffic (30d) | Quality Score | Suggested Action.
AI Refresh Workflow: Clicking the "Refresh" action automatically generates a new content brief based on the current SERP landscape and opens the existing content in the AI Writer Studio with the new brief pre-loaded.
Cross-links: See also SEO Toolkit > Keyword Research > Content Gap Analysis and Market Research > Competitor Research (industry-level gaps).
Page: Content Benchmarking: Benchmarks your content versus competitor pages on structure, coverage, and quality using existing crawl data + Vertex AI. Not a deep competitor research tool; for that see Market Research > Competitor Research.
Tooltip: Content Audit = site content health; Content Gap Analysis = competitor-based topic gaps; Market Research = industry-level topic gaps.
Cross-links: See also SEO Toolkit > Keyword Research > Content Gap Analysis and Market Research > Competitor Research (deep analysis).
Page: Content Freshness Tracker: AI-powered content decay detection and refresh recommendations using Project Memory.
Page: Asset Library
Purpose: A central Digital Asset Management (DAM) for all content and creative assets.
Key Components: A standard file-and-folder interface with Grid and List view toggles. Supports tagging, folder organization, and powerful search/filtering.
Derivatives Generator: Create a multi-size export kit (thumbnail, hero, social variants) from a master asset.
Brand Compliance Checker: Validate contrast, logo placement, and adherence to brand palettes; strict brand mode available.
Versioning & Provenance: Store prompt, seed, model version, and params for reproducibility; recreate or branch new versions.
Page: Content Repurpose
Purpose: Transform an existing blog/article into multiple content types for different channels, grounded in Project Memory.
Inputs & Validation:
- URL Input: Paste a blog URL. Must match the project's base domain (validated); otherwise rejected with guidance.
- Select Existing: Choose a blog from indexed project content (drop-down with search), including drafts in Project Memory.
Prompt Macros (Evidence Chips): `{{key_entities}}`, `{{brand_palette}}`, `{{serp_intent}}` available; chips show source + TTL badges.
Deterministic Rerun: "Recreate with same params" (seed/model/version/params_hash) available from any generated asset.
Data Reuse Chips: Default to last SERP/PSI/GSC/crawl within TTL; refresh toggle shows credit delta.
- Options: Target channels (LinkedIn, X/Twitter, Instagram, Facebook, Email, Ads), tone, audience persona, CTA, reading level.
RAG Grounding & Evidence:
- Use the selected article + Project Memory facts (product USPs, style guide, terminology) for context.
- Show citations for any added claims beyond the source article (SERP/GSC facts) with TTL badges.
Generated Outputs (multi-format):
- LinkedIn Carousel script (slide-by-slide), LinkedIn post + cover image prompt.
- X/Twitter thread (5–10 tweets) with hooks and hashtags.
- Instagram caption variants (short/long) with alt-text suggestions.
- Facebook post copy; YouTube short script (optional) summary.
- Email newsletter blurb (subject lines, preview text, body variants).
- Ad copy set (headline, primary text, description) with policy-safe checker.
- SEO pack: title tags, meta descriptions, FAQs, schema FAQ block.
Brand & Visuals:
- Enforce brand voice and terminology; strict brand mode.
- Offer optional OG/cover image prompts via AI Creative Studio presets; one-click generate.
Credits & Workflow:
- Credit estimator per selected output; caps per session; SSE progress; cancel remaining tasks.
- Save all outputs to Asset Library; send selected items to Social Planner slots; Shortcut: Open Reporting > My Reports to export/download bundles.
Quick Actions:
- Autofill from last AI Writer Studio draft (if same URL exists) and reuse citations
- Auto-suggest channels based on article performance (GSC CTR/impressions)
- Generate visual cover using article entities + brand palette
Market Research
Sidebar Label: Market Research
Purpose: A dedicated section for deep-dive competitor and market analysis.
Quick Actions (Global):
- Shortcut: Generate Executive Brief in Reporting
- Generate content gap report → push ideas to Planner

Page Title: Competitor Research
Page: Competitive Intelligence Dashboard
Purpose: Comprehensive competitor analysis with enhanced visual insights and AI-powered recommendations.
Key Components:
Enhanced Input Form: Domain validation against known competitors list, with AI suggestions for new competitors based on SERP overlap.
Visual Competitor Map: Interactive visualization showing competitive landscape with DCS/ACS score positioning.
Tabbed Interface:
Overview Tab: Enhanced dashboard showing competitor's DCS & ACS scores, visual schema coverage comparison, AI readiness assessment, estimated traffic, and key metrics with screenshot previews.
Organic Research Tab: Detailed analysis with PageSpeed screenshot filmstrips/galleries, content gap identification using Vertex AI, and keyword opportunity scoring.
AI Readiness Gap Analysis: ACS summary showing schema gaps, LLM.txt analysis, and AI optimization opportunities.
Visual Content Analysis: PageSpeed screenshot gallery showing design trends, UX patterns, and visual competitive advantages using Vertex AI Vision.
Paid Research Tab: Enhanced with creative asset analysis, ad copy performance insights, and landing page screenshot galleries.
Cross-link: See also DCS & ACS > Competitive Snapshot for score comparisons and SEO Toolkit > Rank Tracker > Competitors for position tracking.
Auto-infographics: Generate branded visual summaries (DCS/ACS comparisons, schema coverage, performance deltas). Shortcut: Send to Reporting > Report Templates to export/share.
Quick Actions:
- Generate LLM.txt recommendations from ACS gaps (one-click)
- Create ad copy variants from competitor angles (policy-safe)
- Draft counter-positioning blog brief → AI Writer Studio
Data Reuse Chips: Prefer last competitor crawl/PSI/SERP within TTL
Page Title: Competitors
Page: Rankings-only competitor view: track your and competitors' positions over time.
Note: Rankings-only scope.
Cross-links:
• See also DCS & ACS > Competitive Snapshot (score comparison).
• See also Market Research > Competitor Research (deep analysis).
Page Title: Market Explorer
Page: AI Market Explorer
Purpose: An AI-powered tool to analyze market size, trends, and audience demographics.
Key Components: An input for a market or topic (e.g., "B2B SaaS in North America"). The AI generates a report with market size estimations, key players, audience demographics, and emerging trends.
Auto-infographics: Create branded charts/infographics (market size, segments, trends) with SVG-to-image export.
Social & Ads
Sidebar Label: Social & Ads
Purpose: To create social media content and advertising creative.
Note: No social account linking. Assets are exported for manual posting.
Page: Social Planner
Purpose: To create and schedule social media content.
Key Components:
Main View: A visual calendar for planning social posts.
AI Suggestions: AI-powered ideas for content.
Auto-generate Assets: Generate images using campaign metadata and presets with credit estimator.
Quick Actions:
- Fill empty slots with ideas from Planner
- Generate caption variants per slot
- Export content for manual posting
Data Reuse Chips: Use last campaign brief and brand palette; toggle to update
Page: AI Creative Studio
Purpose: To generate on-brand, high-quality creative assets for social media and advertising campaigns using Google's Imagen 2 model.
Key Components:
- **Creative Brief Form:** A guided form to capture the user's requirements:
    - **Format Selector:** Dropdown for specific social media formats (e.g., Facebook Post, Instagram Story, LinkedIn Carousel, Twitter Ad).
    - **Prompt Input:** A text area for the core creative request (e.g., "a futuristic cityscape for a tech product launch").
    - **Brand Voice & Style:** Options to select brand guidelines (colors, logos, fonts) and desired artistic style (e.g., Photorealistic, Minimalist, Abstract).
    - **CTA & Copy:** Fields to input call-to-action text and other copy to be included in the image.
 - **Context Injectors (Project Memory):** Toggle to include relevant scan facts (crawl, PSI, GSC, SERP) and campaign brief data.
 - **Presets Library:** Ready-made templates by social type (LinkedIn Carousel, Facebook Banner, LinkedIn Cover, Instagram Post/Story, X Post) with safe zones.
 - **Reference & Edit:** Reference image/style transfer plus inpainting/outpainting for iterative edits.
 - **Generation Results View:**
    - **Results Grid:** A responsive grid displaying multiple AI-generated image and copy pairings based on the brief.
    - **Filtering & Sorting:** Options to filter results by style, color palette, or other attributes.
 - **Refinement & Export Workflow:**
    - **Action Toolbar:** Hover actions on each result for `Use This Creative`, `Regenerate`, `Edit Prompt`, or `Save to Asset Library`.
    - **Export Options: Shortcut: Send to Reporting > My Reports for export/download. Can also send directly to Social Planner. Note: All external downloads/export bundles must flow through Reporting.
    - **Batch Variations:** Generate multiple variants with lockable brand attributes, parameter sweeps, and a credit estimator.
 - **Typography & Accessibility:** Text templates per preset with auto-contrast checks (AA/AAA) and smart text-fit.
 - **Post-processing:** Background removal, upscaler, smart crops, and compression targets.
 - **Workflow Actions:** Save to Asset Library (with prompt/seed/model metadata), send to Social Planner, or set as Reporting cover.
 - **Deterministic Rerun:** "Recreate with same params" (seed/model/version/params_hash) to reproduce or branch results.
Quick Actions:
- Generate visual set for top 3 Planner items
- Create OG image from AI Writer Studio draft title + entities
- Export variant pack (1:1, 16:9, 9:16) with auto-safe zones
AI Workspace
Sidebar Label: AI Workspace
Purpose: The dedicated workspace for deep, strategic collaboration with our AI.
Page: Strategy Generator
Page Title: AI Strategy Generator
Purpose: A dedicated tool where you input a high-level goal (e.g., "Improve my ACS score"), and the AI synthesizes data from the entire project to produce a comprehensive strategic report.
Page: Prompt Library
Page Title: My Prompt Library
Purpose: A workspace for users to create, save, and manage their own custom prompts for the Global AI Assistant and other AI tools.
Quick Actions:
- Generate quarterly SEO plan from last two scans + trends
- Export exec summary with visuals (auto-infographics)
- Turn strategy items into Planner tasks (bulk)
Data Reuse Chips: Use last DCS/ACS, PSI, GSC summaries; refresh toggles per source
Reporting
Sidebar Label: Reporting
Purpose: To create and automate professional, shareable reports.
Page: My Reports
Page Title: My Reports
Key Components: A table listing all saved and scheduled reports, with actions to View, Edit, Download, or Delete.
Page: Report Templates
Page Title: Report Templates
Key Components: A gallery of pre-built report templates (e.g., "Monthly SEO Performance," "Site Audit Summary"). Each template is a card with a preview image.
CTA: Use Template. This opens a configuration modal where the user can set the date range and other parameters before generating the report.
Auto-generated Visuals: Optional cover and section header images generated from the report scope; assets frozen per template version for consistency.
Blog Evidence Appendix: Optional appendix section that auto-includes citations and evidence used in AI Writer Studio drafts.
Evidence Drawer Integration: Reports can attach artifacts directly from the Evidence Drawer; citations retain source and TTL metadata. Downloads use signed URLs (short TTL).
Note: Evidence Drawer is a single global component available across Dashboard, DCS & ACS, AI Writer Studio, and Reporting with consistent behavior.
Page: Scheduler
Page Title: Report Scheduler
Key Components: An interface to automate the delivery of key reports.
Form Fields: Select Report Template | Recipients (Email) | Frequency (Daily, Weekly, Monthly) | Day of Week/Month.
Primary CTA: Schedule Report.
Quick Actions:
- Generate Monthly SEO Performance from last scan window (with Data Reuse Chips)
- Append Blog Evidence Appendix from selected AI Writer Studio drafts
- Export stakeholder version (redacted costs; clean visuals)

Admin
Sidebar Label: Admin
Purpose: Single admin user management interface for development phase.
Note: Admin functionality is limited to essential user and credit management. Single admin account only - no admin team features.

Page: Admin Dashboard
Page Title: Admin Dashboard
Purpose: Simple administrative command center for user and credit management.
Key Components:
- User Overview: Total users, active users, recent registrations
- Credit System Summary: Total credits issued, consumed, current balances
- Recent Activities: User registrations, credit transactions, system events
- Quick Stats: API usage, error rates, system health indicators
Primary CTAs: Manage Users, Credit Operations, System Status

Page: User Management
Page Title: User Management
Purpose: Essential user administration for development phase.
Key Components:
User Directory Tab:
- User List: Searchable table with user details (email, status, credit balance, last activity)
- User Actions: Create new user, delete user, view user details, suspend/activate account
- Credit Management: Add credits to user, view credit history, adjust balances
- User Status: Active/inactive toggle, account verification status
Quick Actions:
- Create new user (email, password, initial credits)
- Add credits to selected user
- Delete user account (with confirmation)
- Bulk credit operations
Note: No complex role management, permission matrices, or advanced user analytics in development phase.

Page: Security Management
Page Title: Security Management
Purpose: System security monitoring, threat detection, and incident response.
Key Components:
Security Dashboard Tab:
- Threat Detection: Real-time security events, suspicious login patterns, brute force attempts
- Security Metrics: Failed login rates, account lockouts, security rule violations
- Vulnerability Alerts: System security updates, dependency vulnerabilities, configuration issues
- Compliance Status: Security policy adherence, audit readiness, certification status
Audit & Monitoring Tab:
- Security Event Log: Detailed security events with filtering, search, and export capabilities
- Login Analytics: Geographic login patterns, device fingerprinting, anomaly detection
- API Security: Rate limiting status, API key management, endpoint security metrics
- Data Access Audit: Sensitive data access logs, privacy request tracking, data export logs
Incident Response Tab:
- Active Incidents: Current security incidents with severity levels and response status
- Incident History: Past security events with resolution details and lessons learned
- Response Playbooks: Automated incident response workflows and escalation procedures
- Forensic Tools: Log analysis, user activity reconstruction, evidence collection
Quick Actions:
- Emergency system lockdown for security threats
- Generate security compliance report
- Bulk password reset for compromised accounts
- Export security logs for external analysis

Page: System Settings & Configuration
Page Title: System Settings & Configuration
Purpose: Global system configuration and operational parameters.
Key Components:
Application Settings Tab:
- Feature Flags: Enable/disable features across the platform with rollback capabilities
- System Limits: Credit limits, API rate limits, file upload sizes, concurrent users
- Integration Settings: Third-party API configurations, webhook endpoints, service connections
- Maintenance Mode: Scheduled maintenance windows, user notifications, service degradation alerts
Performance & Scaling Tab:
- Resource Allocation: CPU, memory, and storage allocation across services
- Cache Management: Cache invalidation, performance tuning, CDN configuration
- Background Jobs: Queue management, job priorities, retry policies, dead letter queues
- Database Optimization: Query performance, index management, connection pooling
Notification & Communication Tab:
- System Notifications: Broadcast messages, maintenance alerts, feature announcements
- Email Templates: System email customization, delivery settings, bounce handling
- Alert Thresholds: Performance alerts, error rate notifications, capacity warnings
- Communication Channels: Slack integrations, webhook notifications, escalation paths
Quick Actions:
- Deploy configuration changes with rollback capability
- Clear system caches and restart services
- Send system-wide notification to all users
- Generate system configuration backup

Page: Privacy & Compliance Management
Page Title: Privacy & Compliance Management
Purpose: Data privacy, GDPR/CCPA compliance, and regulatory management.
Key Components:
Data Subject Management Tab:
- Data Subject Directory: Searchable registry of data subjects with consent status
- Privacy Request Queue: Pending access, erasure, portability, and rectification requests
- Consent Management: Consent tracking, withdrawal processing, consent analytics
- Data Subject Rights: Request processing workflows, response templates, deadline tracking
Data Retention & Processing Tab:
- Retention Policies: Automated data retention rules, deletion schedules, archive management
- Processing Activities: Data processing activity registry, lawful basis tracking, purpose limitation
- Data Mapping: Data flow visualization, cross-border transfers, processor agreements
- Retention Analytics: Data volume trends, retention compliance, cleanup effectiveness
Compliance Monitoring Tab:
- Privacy Impact Assessments: PIA workflow, risk assessment, mitigation tracking
- Data Breach Management: Incident reporting, notification workflows, regulatory filing
- Compliance Scoring: Privacy regulation adherence, audit readiness, risk assessment
- Regulatory Updates: Privacy law changes, compliance requirements, implementation guidance
Export & Reporting Tab:
- Data Export Tools: Subject data export, system data dumps, compliance reporting
- Privacy Reports: GDPR compliance reports, data processing summaries, consent analytics
- Audit Trail: Privacy-related actions, data access logs, compliance evidence
- Regulatory Filings: Automated report generation for regulatory submissions
Quick Actions:
- Process urgent privacy request with expedited workflow
- Generate comprehensive privacy compliance report
- Execute emergency data retention cleanup
- Export privacy audit trail for regulatory review

Page: System Analytics & Performance
Page Title: System Analytics & Performance
Purpose: Deep system insights, performance monitoring, and operational intelligence.
Key Components:
Performance Analytics Tab:
- System Performance: Response times, throughput, error rates, availability metrics
- Resource Utilization: CPU, memory, disk, network usage across all services
- Database Performance: Query performance, connection pools, index efficiency
- API Analytics: Endpoint usage, rate limiting, error patterns, client behavior
User & Usage Analytics Tab:
- Feature Adoption: Usage patterns, feature popularity, user engagement metrics
- Credit Analytics: Credit consumption patterns, revenue metrics, usage forecasting
- Geographic Distribution: User locations, performance by region, compliance requirements
- Behavioral Analytics: User journeys, conversion funnels, feature abandonment
Business Intelligence Tab:
- Revenue Analytics: Credit sales, subscription metrics, customer lifetime value
- Growth Metrics: User acquisition, retention rates, churn analysis
- Operational Costs: Infrastructure costs, service expenses, cost per user
- Predictive Analytics: Usage forecasting, capacity planning, growth projections
System Health Tab:
- Service Status: Microservice health, dependency status, circuit breaker states
- Error Tracking: Error rates, exception patterns, performance degradation
- Capacity Planning: Resource forecasting, scaling recommendations, bottleneck identification
- SLA Monitoring: Service level agreement compliance, uptime tracking, performance SLAs
Quick Actions:
- Generate executive dashboard for stakeholders
- Export performance data for capacity planning
- Create custom analytics dashboard
- Schedule automated performance reports

## Security & Privacy (Frontend)
- No exposure of business-sensitive information in the frontend. Third-party API keys, service endpoints, and secrets are never rendered to the client.
- DCS rule weights, catalogs, or proprietary scoring logic are not displayed in the UI. High-level explanations only.
- All calls to third-party services are proxied via backend APIs with RBAC and signed URLs (short TTL) where applicable.

---

## Notes: Proposed UI/UX Enhancements for DCS & ACS

These notes capture improvements for DCS & ACS modules and their submenus. They align with backend capabilities recently added (SSE, TTL reuse, ACS endpoints, llm.txt generation, bot logs, orchestration updates) and defer actual frontend wiring until the upcoming UI/UX workshop.

### Global UX Principles
- Consistent secondary navigation tabs across all DCS & ACS subpages.
- Data Reuse Chips: Clearly show when cached results (TTL-fresh or stale-OK) are re-used; add a toggle to force-refresh with credit delta preview.
- Evidence-first interactions: Evidence Drawer for artifacts and signed URLs; avoid exposing provider identifiers.
- Credit Estimator Chips: Surface estimated credits before actions (scans, bulk fixes, SERP refresh); show “saved” credits when cache is reused.
- Error handling: Inline partial results banners (provider failure) with retry guidance; graceful degradation to cached/stale data.
- Accessibility: High-contrast and keyboard navigable components; ARIA for tabs, accordions, and modals.
- Performance: Skeleton loaders, optimistic UI for updates, SSE-driven incremental hydration of widgets.

### Navigation & IA
- Breadcrumbs: `Project / DCS & ACS / {Subpage}` for all submenus.
- Left-side secondary menu for DCS & ACS: Audit Dashboard, Issues, ACS Deep Dive, LLM.txt Generator, Schema Manager, On-Page Checker, Crawled Pages, History & Compare, AI Summary, Visual Health Check, Competitive Snapshot.

### Audit Dashboard
- Stage Chips: Show current orchestration stage with timestamps; include a compact timeline component.
- SSE Progress: Live progress bar and batch counters; include a “Last event” timestamp and automatic retry on SSE disconnect.
- Budget Bar: “Reserved/Committed/Refunded/Saved” counters with tooltips.
- Quick Actions: Quick/Deep audit; disable while scan running; show ETA and queue position if relevant.

### Issues
- Filters: Pillar, Severity, Freshness (TTL state), Status; query-state stored in URL.
- Table: Columns for Issue, Affected Pages, Evidence, Freshness, Estimated Credits to fix.
- Bulk Actions: Preview modal with credit estimate and data reuse signals; one-click apply.
- Evidence Drawer: Inline artifact previews, screenshot thumbnails, signed URL downloads.

### ACS Deep Dive
- Overview Cards: ACS score (0–5), Schema Coverage %, E‑E‑A‑T summary ratios, Content Clusters summary.
- Trends: Sparkline for ACS over last scans; deltas and annotations (e.g., llm.txt added on date).
- Drill-ins: Link to Schema Manager or LLM.txt generator when gaps detected.

### LLM.txt Generator
- Form: Prefill domain; options for allow/deny rules and crawl rate hints; guidance copy.
- Preview: Generated text with syntax highlighting; “Copy”, “Download”, “Save draft” actions.
- History: Show past drafts; indicate provider (Vertex/local) and timestamp.

### Schema Manager
- Coverage Matrix: Schema types by template; coverage bars and missing indicators.
- Template Mapping: Associate templates (e.g., blog post) with schema presets.
- Validation: Run JSON-LD validation and surface errors/warnings.
- Publish: Suggested changes as PR-ready JSON-LD blocks; export/download snippet.

### On-Page Checker
- URL Input with validation against project domain; device toggle (Mobile/Desktop).
- Checks: Title/Meta, Headings structure, Canonicals, Indexability, CWV summary, Links.
- Screenshot Pane: Latest PageSpeed screenshot; compare device views.
- Opportunities: Quick recommendations with “Open in AI Writer” and “Create FAQ schema” shortcuts.

### Crawled Pages
- Paginated Table: URL, Status, Title, Internal/External links, Structured Data flag, Last Crawled.
- Faceted Filters: Path prefix, status code, structured data present, CWV thresholds.
- Drawer: Detail view with metadata, outgoing links preview, last PSI metrics.

### History & Compare
- Scan List: Date, Type (Quick/Deep), Duration, Data Reuse %, Credit Spend.
- Compare Mode: Select two scans; show deltas for DCS, ACS, schema coverage, PSI metrics; highlight improvements/regressions.
- Export: Send comparison snapshot to Reporting.

### AI Summary
- Narrative Summary: AI-generated summary of current scan; cites key evidence with badges.
- Sections: What improved, What regressed, Top 3 recommendations; quick links to relevant modules.

### Visual Health Check
- Gallery: Filmstrips and key screenshots (FID/LCP views) with device toggles.
- Overlays: Core Web Vitals heat overlay (approximate) and above-the-fold markers.
- Compare: Before/After slider for the same URL across scans.

### Competitive Snapshot
- Scoreboard: DCS/ACS comparison table with color-coded deltas; schema coverage side-by-side.
- Visuals: Radar chart for pillar-level contrasts; trend bars for recent scans.
- Actions: “Generate counter-strategy” (opens AI Strategy Generator prefilled), “Create content brief for gap”.

### Backend Integration Notes (for future wiring)
- Use `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/overview` for ACS overview cards.
- Use `GET /api/v1/dcs-acs/projects/{project_id}/scans/{scan_id}/acs/recommendations` for rec lists.
- Use `POST /api/v1/dcs-acs/projects/{project_id}/llm-txt/generate` for generator; persist drafts via artifacts.
- Use `POST /api/v1/dcs-acs/projects/{project_id}/bot-logs/parse` to compute AI bot activity.
- Respect SSE events from `sse_manager` and show partial results banners when PSI/SERP/GSC providers fail.

### Empty/Loading/Error State Patterns
- Empty: Show clear guidance and contextual CTAs (e.g., Run Quick Audit).
- Loading: Skeletons for cards/tables; SSE-connected indicator.
- Error: Partial results panel with retry; show cached/stale fallback badge when present.

