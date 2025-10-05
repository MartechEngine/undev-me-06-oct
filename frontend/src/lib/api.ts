import { apiClient as coreApiClient } from './api/core';
export const apiClient = coreApiClient;
import { authApi } from './api/auth';
import { usersApi } from './api/users';
import { projectsApi } from './api/projects';
import { budgetsApi } from './api/budgets';
import { notificationsApi } from './api/notifications';
import { scansApi } from './api/scans';
import { dcsApi } from './api/dcs';
export type { CrawledPageRecord, CrawledPagesListResponse } from './api/dcs';
import { creditsApi, creditPacksApi } from './api/credits';
import { paymentsApi } from './api/payments';
import { rankTrackerApi } from './api/rankTracker';
import { gscApi } from './api/gsc';
import { reportingApi } from './api/reporting';
import { aiWriterApi } from './api/aiWriter';
import { marketExplorerApi } from './api/marketExplorer';
import { contentRepurposeApi } from './api/contentRepurpose';
import { contentPlannerApi } from './api/contentPlanner';
import { contentAuditApi } from './api/contentAudit';
import { contentBenchmarkingApi } from './api/contentBenchmarking';
import { assetLibraryApi } from './api/assetLibrary';
import { artifactsApi } from './api/artifacts';
export type ID = string | number;

export interface User {
  id: ID;
  email: string;
  full_name?: string;
}

// Notifications types
export interface NotificationItem {
  id: number;
  type: string;
  title: string;
  content: string;
  link_url?: string | null;
  priority: string; // low | normal | high | urgent
  metadata?: Record<string, unknown> | null;
  user_id: number;
  project_id?: number | null;
  is_read: boolean;
  created_at: string;
  expires_at?: string | null;
  is_expired: boolean;
}

export interface NotificationListResponse {
  notifications: NotificationItem[];
  total_count?: number | null;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface UnreadCount { unread_count: number }

export interface IssueDetailResponse {
  issue: {
    id: ID;
    name?: string;
    pillar?: string;
    severity?: string;
    freshness_state?: string;
    affected_pages_count?: number;
    key_metrics?: Array<{ name: string; value: unknown; unit?: string; threshold?: number }>;
    description?: string;
    why_it_matters?: string;
    how_calculated?: string;
    example_pages?: Array<{ url: string; title?: string; metric_value?: unknown; screenshot_url?: string }>;
    suggested_actions?: string[];
    estimated_impact?: string;
    effort_level?: string;
  };
  all_affected_pages: Array<{ url: string; title?: string; metric_value?: unknown; screenshot_url?: string }>;
  trend_data?: Record<string, unknown>;
  related_issues?: string[];
}

export interface Project {
  id: ID;
  name: string;
  url?: string;
  domain?: string;
  primary_domain?: string;
  dcsScore?: number;
  criticalIssues?: number;
  trackedKeywords?: number;
  lastAudit?: string;
}

export interface CreditBalance {
  balance: number;
  currency?: string;
}

export interface CreditLedgerEntry {
  id: ID;
  user_id: ID;
  amount: number;
  transaction_type: string;
  description?: string;
  created_at: string;
}

export interface CreditLedgerResponse {
  items: CreditLedgerEntry[];
  total?: number;
}

// Credit Reservations (align with backend/app/schemas/credit.py)
export interface CreditReservationOut {
  id: number;
  reservation_key: string;
  user_id: number;
  reserved_amount: number;
  committed_amount: number;
  refunded_amount: number;
  status: string;
  expires_at: string;
  meta: Record<string, unknown>;
  created_at: string;
  updated_at?: string | null;
}

export interface ReserveResponse {
  reservation: CreditReservationOut;
  available: number;
  balance: number;
}

export interface ReservationMutationResponse {
  reservation: CreditReservationOut;
  balance: number;
}

export interface ConsumeResponse {
  balance: number;
}

export interface CreditPack {
  id: ID;
  sku: string;
  name: string;
  credits_awarded: number;
  currency: string;
  price_subunits: number;
  bonus_percentage: number;
  is_active: boolean;
}

export interface PaymentGateway {
  id: string;
  name: string;
  supported: boolean;
}

export interface PaymentGatewaysResponse {
  available_gateways: string[];
  gateway_info: Record<string, unknown>;
  default_currency: string;
  credit_value_usd: number;
}

// Rank Tracker types
export interface StartTrackingRequest {
  keyword: string;
  target_url?: string | null;
  location?: string | null;
  search_engine?: 'google' | 'bing' | 'yahoo';
  device?: 'desktop' | 'mobile' | 'tablet';
  check_frequency?: 'daily' | 'weekly' | 'monthly';
}

export interface UpdateTrackingRequest {
  status: 'active' | 'paused' | 'stopped';
}

export interface TrackedKeywordItem {
  id: number;
  keyword: string;
  target_url?: string | null;
  status: string;
  search_engine: string;
  location?: string | null;
  device: string;
  check_frequency: string;
  last_checked?: string | null;
  next_check?: string | null;
  total_checks: number;
  total_cost: number;
  current_position?: number | null;
  position_change?: number | null;
  search_volume?: number | null;
  created_at: string;
}

export interface TrackedKeywordsResponse {
  keywords: TrackedKeywordItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface RankingHistoryEntry {
  date: string;
  position?: number | null;
  position_change?: number | null;
  search_volume?: number | null;
  cpc?: number | null;
  competition?: number | null;
  ranking_url?: string | null;
  title?: string | null;
  description?: string | null;
  click_through_rate?: number | null;
  search_visibility?: number | null;
  serp_features: Record<string, unknown>;
  competitor_positions?: Record<string, unknown>;
}

export interface RankingHistoryResponse {
  history: RankingHistoryEntry[];
  summary: {
    total_checks: number;
    average_position?: number | null;
    best_position?: number | null;
    worst_position?: number | null;
    current_position?: number | null;
    position_trend?: string | null;
  };
  keyword_id: number;
  days: number;
}

export interface KeywordCompetitorsResponse {
  competitors: Array<{ domain: string; position?: number | null; title?: string; description?: string; url?: string }>;
  keyword_id: number;
  check_date: string;
  total_competitors: number;
}

export interface RankTrackerStatsResponse {
  project_id: number;
  total_keywords: number;
  active_keywords: number;
  paused_keywords: number;
  average_position?: number | null;
  top_10_keywords: number;
  top_3_keywords: number;
  total_cost: number;
  total_checks: number;
  recent_improvements: number;
  recent_declines: number;
  keywords_with_data: number;
}

// 2FA (TOTP) types
export interface TOTPEnrollResponse {
  secret: string;
  provisioning_uri: string;
  backup_codes: string[];
  qr_code_url: string;
}

export interface TOTPStatusResponse {
  is_enabled: boolean;
  backup_codes_remaining: number;
}

// GSC Top Keywords types
export interface GscTopKeywordItem {
  query: string;
  total_clicks: number;
  total_impressions: number;
  avg_ctr: number;
  avg_position: number;
}

export interface GscTopKeywordsResponse {
  keywords: GscTopKeywordItem[];
}

// Market Explorer types
export type MarketSegment =
  | 'b2b_saas'
  | 'b2c_ecommerce'
  | 'fintech'
  | 'healthcare'
  | 'education'
  | 'real_estate'
  | 'automotive'
  | 'retail'
  | 'manufacturing'
  | 'consulting'
  | 'media_entertainment'
  | 'travel_hospitality'
  | 'food_beverage'
  | 'fashion_beauty'
  | 'technology'
  | 'other';

export type MarketAnalysisStatus =
  | 'queued'
  | 'analyzing'
  | 'generating_insights'
  | 'creating_visuals'
  | 'completed'
  | 'failed'
  | 'cancelled';

export interface MarketAnalysisRequest {
  market_name: string;
  market_segment: MarketSegment;
  target_geography: string[];
  market_size_estimate?: string;
  analysis_depth?: 'basic' | 'standard' | 'comprehensive';
  include_competitors?: boolean;
  include_trends?: boolean;
  include_opportunities?: boolean;
  include_threats?: boolean;
  include_swot?: boolean;
}

export interface MarketAnalysisResponse {
  explorer_id: string;
  status: MarketAnalysisStatus;
  message: string;
  estimated_completion_minutes?: number | null;
}

export interface MarketAnalysisProgress {
  explorer_id: string;
  status: MarketAnalysisStatus;
  progress_percentage: number;
  current_stage?: string | null;
  estimated_remaining_minutes?: number | null;
}

export interface MarketAnalysisSummary {
  explorer_id: string;
  market_name: string;
  status: MarketAnalysisStatus;
  progress_percentage: number;
  total_competitors: number;
  total_trends: number;
  total_opportunities: number;
  market_scores: Record<string, number | null>;
  key_insights: string[];
  recommendations: string[];
  analysis_duration_minutes?: number | null;
  confidence_score?: number | null;
  created_at: string;
  completed_at?: string | null;
}

export interface MarketCompetitorItem {
  company_name: string;
  competitor_tier: string;
  market_share_percentage?: number;
  revenue_estimate?: string;
  seo_strength_score?: number;
}

export interface MarketAnalysisDetail extends MarketAnalysisSummary {
  competitors: MarketCompetitorItem[];
  trends: Record<string, unknown>[];
  opportunities: Record<string, unknown>[];
  swot_analysis?: Record<string, unknown> | null;
  visual_assets: Array<Record<string, unknown>>;
}

// Reporting types
export interface ReportingProjectReport {
  id: number;
  name: string;
  scan_count: number;
}

export interface ReportingSummary {
  total_reports: number;
  reports_this_month: number;
  scheduled_reports: number;
  template_usage: Record<string, number>;
}

export interface ReportsListResponse {
  reports: ReportDetail[];
  total: number;
  limit: number;
  offset: number;
}

export interface ReportDetail {
  id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
  template_id?: string;
  project_id?: number;
}

// AI Writer Studio Types
export interface WritingSessionCreate {
  title: string;
  content_type: string;
  project_id?: number;
  template_id?: string;
  brief_content?: string;
  target_audience?: string;
}

export interface WritingSessionUpdate {
  title?: string;
  brief_content?: string;
  main_content?: string;
  notes_content?: string;
  status?: string;
  citations_used?: Array<{ id: string; title: string; source: string; timestamp: string }>;
}

export interface WritingSessionResponse {
  id: string;
  title: string;
  content_type: string;
  status: string;
  brief_content?: string;
  main_content?: string;
  notes_content?: string;
  current_score?: number;
  score_breakdown?: Record<string, unknown>;
  word_count: number;
  reading_time_minutes?: number;
  research_sources?: Array<Record<string, unknown>>;
  citations_used?: Array<Record<string, unknown>>;
  fact_check_status?: string;
  ai_suggestions_count: number;
  ai_rewrites_count: number;
  created_at: string;
  updated_at: string;
  last_saved_at?: string;
}

export interface AIAssistanceRequest {
  interaction_type: string;
  panel_context: string;
  user_prompt: string;
  current_content?: string;
  target_length?: number;
  tone?: string;
  audience?: string;
}

export interface AIAssistanceResponse {
  interaction_id: string;
  response_content: string;
  suggestions?: string[];
  research_sources?: Array<Record<string, unknown>>;
  confidence_score?: number;
  response_time_ms: number;
  tokens_used: number;
}

export interface ContentScoreRequest {
  content: string;
  content_type: string;
  target_audience?: string;
  seo_keywords?: string[];
}

export interface ContentScoreResponse {
  overall_score: number;
  score_breakdown: Record<string, number>;
  recommendations: string[];
  word_count: number;
  reading_time_minutes: number;
  readability_grade?: string;
}

export interface TemplateCreateRequest {
  name: string;
  content_type: string;
  category?: string;
  template_data: Record<string, unknown>;
  is_public?: boolean;
}

export interface TemplateUpdateRequest {
  name?: string;
  content_type?: string;
  category?: string;
  template_data?: Record<string, unknown>;
  is_public?: boolean;
}

// Reporting Template types
export interface TemplateResponse {
  id: string;
  name: string;
  content_type: string;
  category?: string;
  template_data: Record<string, unknown>;
  is_public?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface TemplatesListResponse {
  templates: TemplateResponse[];
  total: number;
  limit: number;
  offset: number;
}

// Asset Library Types
export interface AssetResponse {
  id: string;
  filename: string;
  original_filename: string;
  file_size: number;
  mime_type: string;
  asset_type: string;
  status: string;
  title?: string;
  description?: string;
  alt_text?: string;
  metadata?: Record<string, unknown>;
  folder_id?: string | null;
  is_public: boolean;
  is_favorite: boolean;
  download_count: number;
  view_count: number;
  created_at: string;
  updated_at: string;
  tags: string[];
}

export interface FolderResponse {
  id: string;
  name: string;
  description?: string;
  color?: string;
  parent_id?: string | null;
  path: string;
  is_public: boolean;
  asset_count: number;
  created_at: string;
  updated_at: string;
}

export interface CollectionResponse {
  id: string;
  name: string;
  description?: string;
  cover_asset_id?: string | null;
  is_public: boolean;
  is_shared: boolean;
  asset_count: number;
  created_at: string;
  updated_at: string;
}

export interface AssetUploadResponse {
  asset_id: string;
  filename: string;
  status: string;
  message: string;
}

export interface SignedUrlResponse {
  url: string;
  expires_at?: string | null;
}

// Content Repurpose Types
export interface OutputConfig {
  type: string;
  variants?: number;
  platform?: string;
  tone?: string;
  target_audience?: string;
  custom_instructions?: string;
}

export interface ContentRepurposingJobCreate {
  title: string;
  description?: string;
  source_content: string;
  source_url?: string;
  source_type?: string;
  target_outputs: OutputConfig[];
  generation_config?: Record<string, unknown>;
}

export interface RepurposeOutput {
  id: number;
  job_id: number;
  output_type: string;
  title: string;
  content: string;
  quality_score?: number;
  word_count?: number;
  character_count?: number;
  target_platform?: string;
  target_audience?: string;
  tone?: string;
  status: string;
  credits_used: number;
  generated_at: string;
}

export interface ContentRepurposingJobResponse {
  id: number;
  user_id: number;
  project_id: number;
  title: string;
  description?: string;
  status: string;
  source_content: string;
  source_url?: string;
  source_type?: string;
  target_outputs: Record<string, unknown>[];
  generation_config?: Record<string, unknown>;
  estimated_credits?: number;
  consumed_credits: number;
  total_outputs: number;
  completed_outputs: number;
  failed_outputs: number;
  outputs_generated?: Record<string, unknown>[];
  generation_summary?: Record<string, unknown>;
  correlation_id?: string;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
  updated_at: string;
  outputs: RepurposeOutput[];
}

export interface CreditEstimateRequest {
  source_content: string;
  target_outputs: OutputConfig[];
}

export interface CreditEstimateResponse {
  estimated_credits: number;
  breakdown: Record<string, unknown>;
  can_afford: boolean;
  available_credits: number;
}

export interface ReportingOut {
  summary: ReportingSummary;
  projects: ReportingProjectReport[];
}

export interface ReportingListItem {
  id: number;
  name?: string;
  status?: string;
  updated_at?: string;
}

export interface ReportingListResponse {
  items: ReportingListItem[];
  total: number;
  page: number;
  page_size: number;
}

// Dev Status types
export interface DevStatusResponse {
  environment: {
    dev_mode: boolean;
    frontend_url?: string;
    api_base?: string;
    log_level?: string;
  };
  mock_services: Record<string, unknown>;
  user_experience: Record<string, unknown>;
  payment_system: {
    currency?: string;
    credit_value_usd?: number;
    available_gateways?: string[];
    timeout_minutes?: number;
  };
  real_time_services: {
    sse_manager_active?: boolean;
    scan_orchestrator_active?: number;
    job_processor_stats?: Record<string, unknown>;
  };
  storage: Record<string, unknown>;
  email_testing: Record<string, unknown>;
  simulation: Record<string, unknown>;
}

export interface PaymentOrderOut {
  id: ID;
  gateway: string;
  gateway_order_id?: string;
  gateway_payment_url?: string | null;
  credit_pack_id: ID;
  currency: string;
  amount_usd: number;
  credits_to_award: number;
  status: string;
}

// Scans & DCS minimal types
export interface Scan {
  id: ID;
  project_id?: ID;
  type?: string;
  target?: string;
  status?: string;
  created_at?: string;
}

export interface ResponseMessage { msg: string }

export interface RecentScanItem {
  scan_id: string;
  status: string;
  created_at: string;
  completed_at?: string | null;
  dcs_score?: number | null;
}

export interface RecentScansResponse { scans: RecentScanItem[] }

export interface PillarScore {
  name: string;
  score: number;
  weight: number;
  trend?: string;
  issues_count?: number;
  top_issues?: string[];
}

export interface DcsSummary {
  // Canonical fields from backend ScanSummaryResponse
  scan_id: string;
  project_id: number;
  scan_type: string;
  status: string;
  created_at: string;
  completed_at?: string | null;
  dcs_scores: {
    overall_score: number;
    trend?: string;
    pillars: PillarScore[];
    catalog_version: string;
    catalog_checksum: string;
  };
  freshness_map: {
    fresh_percent: number;
    stale_percent: number;
    degraded_percent: number;
    unavailable_percent: number;
  };
  cost_summary: {
    credits_spent: number;
    credits_saved: number;
    api_calls_made: number;
    cache_hits: number;
  };
  total_issues: number;
  critical_issues: number;
  pages_analyzed: number;

  // Backward-compat optional fields used in older UI
  scanId?: ID;
  projectId?: ID;
  scores?: Record<string, number>;
  metrics?: Record<string, unknown>;
}
export interface DcsIssue {
  id: ID;
  // Backend fields
  name?: string; // issue name
  title?: string; // alternative to name
  pillar?: string; // category/pillar
  category?: string; // alternative to pillar
  severity?: string; // critical | high | medium | low
  freshness_state?: string; // fresh | stale | degraded
  affected_pages_count?: number;
  description?: string;
  path?: string; // URL path if applicable
  details?: Record<string, unknown>;
  estimated_credits?: number; // credits required to fix this issue
}

export interface DcsIssuesResponse {
  scan_id?: string;
  issues: DcsIssue[];
  total_count?: number;
  page?: number;
  page_size?: number;
  applied_filters?: Record<string, unknown>;
}

// Evidence items for issues (shape normalized on FE)
export interface DcsIssueEvidenceItem {
  id: string;
  title?: string;
  source?: string;
  url?: string;
  timestamp?: string;
  ttl_minutes?: number;
}

// Evidence manifest (signed URLs for artifacts)
export interface EvidenceItem {
  id: string;
  title?: string;
  source?: string;
  url?: string; // original URL if any
  signed_url?: string; // short-lived signed URL for direct access
  expires_at?: string; // ISO expiry if signed
  provider?: string;
  gcs_uri?: string;
  uri?: string;
}

export interface EvidenceManifest {
  evidence: EvidenceItem[];
  // allow any additional fields present in manifests
  [key: string]: unknown;
}

export interface DcsIssueDetail {
  id: string;
  title: string;
  severity: string;
  category: string;
  status: string;
  description: string;
  impact: {
    performance_score: number;
    affected_pages: number;
    estimated_fix_time: string;
  };
  technical_details: {
    rule_id: string;
    lighthouse_audit: string;
    affected_resources: string[];
  };
  recommendations: Array<{
    priority: string;
    action: string;
    description: string;
  }>;
  created_at: string;
  updated_at: string;
}

// Mapper function to transform backend IssueDetailResponse to frontend DcsIssueDetail
export const mapIssueDetailResponse = (response: IssueDetailResponse): DcsIssueDetail => {
  const { issue, all_affected_pages } = response;
  
  return {
    id: String(issue.id),
    title: issue.name || 'Untitled Issue',
    severity: issue.severity || 'medium',
    category: issue.pillar || 'Technical',
    status: issue.freshness_state || 'fresh',
    description: issue.description || 'No description available',
    impact: {
      performance_score: 0, // Could be derived from key_metrics if available
      affected_pages: issue.affected_pages_count || all_affected_pages.length,
      estimated_fix_time: issue.effort_level || 'medium',
    },

    technical_details: {
      rule_id: String(issue.id),
      lighthouse_audit: issue.how_calculated || 'N/A',
      affected_resources: all_affected_pages.map(page => page.url),
    },
    recommendations: issue.suggested_actions?.map((action, index) => ({
      priority: index === 0 ? 'high' : 'medium',
      action: action,
      description: action,
    })) || [],
    created_at: new Date().toISOString(), // Backend doesn't provide this yet
    updated_at: new Date().toISOString(), // Backend doesn't provide this yet
  };
};

// Scan accepted response (backend returns { msg, scan_id })
export interface ScanAccepted {
  msg: string;
  scan_id: string;
}

// API endpoint helpers
export const api = {
  // Auth endpoints
  auth: authApi,
  
  // User endpoints
  users: usersApi,
  
  // Project endpoints
  projects: projectsApi,
  
  // Notifications endpoints
  notifications: notificationsApi,

  // Scan endpoints
  scans: scansApi,
  
  // DCS Results endpoints
  dcs: dcsApi,
  
  // Credits endpoints
  credits: creditsApi,
  
  // Credit packs endpoints
  creditPacks: creditPacksApi,
  
  // Payment endpoints
  payments: paymentsApi,
  
  // Rank Tracker endpoints
  rankTracker: rankTrackerApi,

  // GSC endpoints
  gsc: gscApi,

  // Reporting endpoints
  reporting: reportingApi,

  // AI Writer Studio endpoints
  aiWriter: aiWriterApi,

  // Content Repurpose endpoints
  contentRepurpose: contentRepurposeApi,

  // Market Explorer endpoints
  marketExplorer: marketExplorerApi,

  // Content Planner endpoints
  contentPlanner: contentPlannerApi,

  // Content Audit endpoints
  contentAudit: contentAuditApi,

  // Content Benchmarking endpoints (Competitive Features)
  contentBenchmarking: contentBenchmarkingApi,

  // Asset Library endpoints
  assetLibrary: assetLibraryApi,

  // Artifacts / Evidence endpoints
  artifacts: artifactsApi,

  // Budgets endpoints
  budgets: budgetsApi,

  // Dev Status endpoints
  devStatus: { status: () => apiClient.get<DevStatusResponse>('/api/v1/dev/status') },
};

export default apiClient;
