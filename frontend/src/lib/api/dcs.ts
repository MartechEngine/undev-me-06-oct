import { apiClient } from './core';

const getHttpStatus = (error: unknown): number | undefined => {
  const responseStatus = (error as { response?: { status?: number } })?.response?.status;
  if (typeof responseStatus === 'number') {
    return responseStatus;
  }
  const status = (error as { status?: number })?.status;
  return typeof status === 'number' ? status : undefined;
};

// Helper: gracefully fall back to legacy endpoints when aliases are unavailable
const withAliasFallback = async <T>(primary: () => Promise<{ data: T }>, legacy: () => Promise<{ data: T }>): Promise<{ data: T }> => {
  try {
    return await primary();
  } catch (e: unknown) {
    if (isNotFoundError(e)) {
      return await legacy();
    }
    throw e;
  }
};

const isNotFoundError = (error: unknown): boolean => getHttpStatus(error) === 404;

const extractErrorMessage = (error: unknown, fallback: string): string => {
  if (error instanceof Error && error.message) {
    return error.message;
  }
  const responseData = (error as { response?: { data?: unknown } })?.response?.data;
  if (typeof responseData === 'string' && responseData) {
    return responseData;
  }
  if (responseData && typeof responseData === 'object') {
    const data = responseData as { detail?: unknown; message?: unknown; error?: unknown };
    const candidates = [data.detail, data.message, data.error];
    for (const candidate of candidates) {
      if (typeof candidate === 'string' && candidate) {
        return candidate;
      }
    }
  }
  return fallback;
};

export interface PillarScore {
  name: string;
  score: number;
  weight: number;
  trend?: string;
  issues_count?: number;
  top_issues?: string[];
}

export interface DcsSummary {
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
}

// Minimal ACS types used by UI components
export interface ACSOverviewResponse {
  acs_score?: number;
  readiness?: {
    citation_score?: number | string;
    schema_coverage?: number; // 0..1
    llm_txt?: boolean;
    author_markup?: boolean;
    [key: string]: unknown;
  };
  [key: string]: unknown;
}

export interface ACSRecommendationItem {
  id: string | number;
  title: string;
  priority?: string; // e.g., high | medium | low
  description?: string;
}

export interface ACSRecommendationsResponse {
  recommendations: ACSRecommendationItem[];
  [key: string]: unknown;
}

// llm.txt drafts
export interface LlmTxtDraft {
  draft_id: string;
  project_id: number;
  domain?: string;
  provider?: string | null;
  updated_at: string;
  created_at?: string;
  content: string;
}

export interface LlmTxtDraftList {
  drafts: LlmTxtDraft[];
  total_count: number;
}

export interface CoreWebVitalsResponse {
  summary?: {
    lcp?: number;
    cls?: number;
    fid?: number;
    inp?: number;
    fcp?: number;
  };
  metrics?: Record<string, unknown>;
  project_id?: number;
  lcp_seconds?: number;
  fid_ms?: number;
  cls_score?: number;
  category?: { lcp?: string; fid?: string; cls?: string; [key: string]: unknown };
  collected_at?: string;
  [key: string]: unknown;
}

export interface ScreenshotStats {
  project_id: number;
  total_pages: number;
  total_scans: number;
  screenshots_available: number;
  ai_insights_generated: number;
  storage_used: string;
  last_updated: string;
  [key: string]: unknown;
}

export interface ScreenshotStatsApiResponse {
  success: boolean;
  data: ScreenshotStats;
  message?: string;
}

export interface PageScreenshot {
  scan_id?: string;
  type?: string;
  url?: string | null;
  timestamp?: string | null;
  dimensions?: { width?: number; height?: number; [key: string]: unknown } | null;
  device_type?: string;
  quality_score?: number;
  file_size?: string;
  [key: string]: unknown;
}

export interface PageScreenshotsData {
  page_id: number;
  url: string;
  title?: string | null;
  screenshots: PageScreenshot[];
  ai_insights?: unknown[] | null;
  annotations?: unknown[] | null;
  metadata?: Record<string, unknown> | null;
}

export interface PageScreenshotsApiResponse {
  success: boolean;
  data: PageScreenshotsData;
  message?: string;
}

export interface BulkPageScreenshotsData {
  project_id: number;
  pages: PageScreenshotsData[];
  total_screenshots: number;
  generated_at: string;
}

export interface BulkPageScreenshotsApiResponse {
  success: boolean;
  data: BulkPageScreenshotsData;
  message?: string;
}

export interface VisualHealthSummary {
  project_id: number;
  core_web_vitals: CoreWebVitalsResponse | null;
  screenshot_stats: ScreenshotStats | null;
  last_refreshed_at: string;
  has_data: boolean;
  errors?: {
    core_web_vitals?: string;
    screenshot_stats?: string;
  };
}

export interface CrawledPageRecord {
  id: number;
  url: string;
  title?: string | null;
  status_code?: number | null;
  word_count?: number | null;
  crawled_at?: string | null;
  depth?: number | null;
  robots_allowed?: boolean | null;
  http_status?: number | null;
  last_crawled_at?: string | null;
  [key: string]: unknown;
}

export interface CrawledPagesListResponse {
  pages: CrawledPageRecord[];
  total: number;
  limit: number;
  offset: number;
}

export interface OnPageFactor {
  category: string;
  status?: string;
  score?: number;
  current?: string;
  recommendation?: string;
  impact?: string;
  details?: Record<string, unknown>;
}

export interface OnPageCompetitor {
  position?: number;
  url: string;
  title?: string;
  word_count?: number;
  keyword_density?: string;
  load_time?: string;
  score?: number;
  metadata?: Record<string, unknown>;
}

export interface OnPageCheckResponse {
  analysis_id?: string;
  overall_score?: number;
  grade?: string;
  summary?: Record<string, unknown>;
  metrics?: Record<string, number | string | null>;
  factors?: OnPageFactor[];
  recommendations?: OnPageFactor[];
  competitors?: OnPageCompetitor[];
  created_at?: string;
  refreshed_at?: string;
  metadata?: Record<string, unknown>;
}

export interface OnPageCheckPayload {
  url: string;
  keyword?: string;
  device?: 'desktop' | 'mobile';
  refresh?: boolean;
}

export interface IssueDetailResponse {
  issue: {
    id: string | number;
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

export interface DcsIssue {
  id: string | number;
  name?: string;
  pillar?: string;
  severity?: string;
  freshness_state?: string;
  affected_pages_count?: number;
  description?: string;
  title?: string;
  category?: string;
  path?: string;
  details?: Record<string, unknown>;
  estimated_credits?: number;
}

export interface DcsIssuesResponse {
  scan_id?: string;
  issues: DcsIssue[];
  total_count?: number;
  page?: number;
  page_size?: number;
  applied_filters?: Record<string, unknown>;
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
      performance_score: 0,
      affected_pages: issue.affected_pages_count || all_affected_pages.length,
      estimated_fix_time: issue.effort_level || 'medium',
    },
    technical_details: {
      rule_id: String(issue.id),
      lighthouse_audit: issue.how_calculated || 'N/A',
      affected_resources: all_affected_pages.map((p) => p.url),
    },
    recommendations: issue.suggested_actions?.map((action, idx) => ({
      priority: idx === 0 ? 'high' : 'medium',
      action,
      description: action,
    })) || [],
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
};

export const dcsApi = {
  // ACS endpoints: prefer latest scan if scanId not provided
  acsOverviewByScan: (projectId: number, scanId: string) =>
    withAliasFallback<ACSOverviewResponse>(
      () => apiClient.get<ACSOverviewResponse>(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/acs/overview`),
      () => apiClient.get<ACSOverviewResponse>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/acs/overview`)
    ),
  acsRecommendationsByScan: (projectId: number, scanId: string) =>
    withAliasFallback<ACSRecommendationsResponse>(
      () => apiClient.get<ACSRecommendationsResponse>(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/acs/recommendations`),
      () => apiClient.get<ACSRecommendationsResponse>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/acs/recommendations`)
    ),
  acsOverview: async (projectId: number) => {
    const latest = await withAliasFallback<DcsSummary>(
      () => apiClient.get<DcsSummary>(`/api/v1/dcs-acs/projects/${projectId}/scans/latest/summary`),
      () => apiClient.get<DcsSummary>(`/api/v1/scans/projects/${projectId}/scans/latest/summary`)
    );
    const sid = String(latest.data?.scan_id || '');
    const status = String(latest.data?.status || '');
    // Don't make API call if scan_id is "not_found" or status is "not_found"
    if (!sid || sid === 'not_found' || status === 'not_found') {
      return { data: {} as ACSOverviewResponse };
    }
    return dcsApi.acsOverviewByScan(projectId, sid);
  },
  acsRecommendations: async (projectId: number) => {
    const latest = await withAliasFallback<DcsSummary>(
      () => apiClient.get<DcsSummary>(`/api/v1/dcs-acs/projects/${projectId}/scans/latest/summary`),
      () => apiClient.get<DcsSummary>(`/api/v1/scans/projects/${projectId}/scans/latest/summary`)
    );
    const sid = String(latest.data?.scan_id || '');
    const status = String(latest.data?.status || '');
    // Don't make API call if scan_id is "not_found" or status is "not_found"
    if (!sid || sid === 'not_found' || status === 'not_found') {
      return { data: { recommendations: [] } as ACSRecommendationsResponse };
    }
    return dcsApi.acsRecommendationsByScan(projectId, sid);
  },
  coreWebVitals: (projectId: number) =>
    apiClient.get<CoreWebVitalsResponse>(`/api/v1/dcs-acs/projects/${projectId}/performance/core-web-vitals`),

  latestSummary: (projectId: number) =>
    withAliasFallback<DcsSummary>(
      () => apiClient.get<DcsSummary>(`/api/v1/dcs-acs/projects/${projectId}/scans/latest/summary`),
      () => apiClient.get<DcsSummary>(`/api/v1/scans/projects/${projectId}/scans/latest/summary`)
    ),
  issueDetail: (projectId: number, issueId: string) =>
    apiClient.get<IssueDetailResponse>(`/api/v1/projects/${projectId}/issues/${issueId}`)
      .then((response) => ({ ...response, data: mapIssueDetailResponse(response.data) })),
  issueEvidence: (projectId: number, issueId: string, types?: string[]) => {
    const params = types && types.length > 0 ? { evidence_types: types } : {};
    return apiClient.get(`/api/v1/projects/${projectId}/issues/${issueId}/evidence`, { params });
  },
  scanSummary: (scanId: string, projectId: number) =>
    withAliasFallback<DcsSummary>(
      () => apiClient.get<DcsSummary>(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/summary`),
      () => apiClient.get<DcsSummary>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/summary`)
    ),
  scanIssues: (scanId: string, projectId: number, params?: Record<string, unknown>) =>
    withAliasFallback<DcsIssuesResponse>(
      () => apiClient.get<DcsIssuesResponse>(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/issues`, { params }),
      () => apiClient.get<DcsIssuesResponse>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/issues`, { params })
    ),
  virtualizedIssues: (
    scanId: string,
    projectId: number,
    params?: { page?: number; page_size?: number; pillar?: string; severity?: string; freshness_state?: string; sort_by?: string; sort_order?: 'asc' | 'desc' }
  ) => withAliasFallback(
      () => apiClient.get(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/issues/virtualized`, { params }),
      () => apiClient.get(`/api/v1/scans/projects/${projectId}/scans/${scanId}/issues/virtualized`, { params })
    ),
  issueChips: (scanId: string, projectId: number, issueId: string) =>
    withAliasFallback(
      () => apiClient.get(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/issues/${issueId}/chips`),
      () => apiClient.get(`/api/v1/scans/projects/${projectId}/scans/${scanId}/issues/${issueId}/chips`)
    ),
  bulkActionPreview: (projectId: number, scanId: string, actionId: string, issueIds: string[]) =>
    apiClient.get(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/issues/bulk-action-preview`, { params: { action_id: actionId, issue_ids: issueIds } }),
  executeBulkAction: (projectId: number, scanId: string, actionId: string, payload: { issue_ids: string[]; action_params?: Record<string, unknown> }) =>
    apiClient.post(`/api/v1/dcs-acs/projects/${projectId}/scans/${scanId}/issues/bulk-action`, payload, { params: { action_id: actionId } }),
  // llm.txt generator and bot logs
  generateLlmTxt: (projectId: number, domain?: string) =>
    apiClient.post<{ project_id: number; domain: string; content: string; provider?: string; updated_at: string }>(
      `/api/v1/dcs-acs/projects/${projectId}/llm-txt/generate`,
      domain ? { domain } : {}
    ),
  saveLlmTxtDraft: (projectId: number, payload: { domain?: string; content: string }) =>
    apiClient.post<LlmTxtDraft>(
      `/api/v1/dcs-acs/projects/${projectId}/llm-txt/drafts`,
      payload
    ),
  listLlmTxtDrafts: (projectId: number, limit = 10) =>
    apiClient.get<LlmTxtDraftList>(
      `/api/v1/dcs-acs/projects/${projectId}/llm-txt/drafts`,
      { params: { limit } }
    ),
  getLlmTxtDraft: (projectId: number, draftId: string | number) =>
    apiClient.get<LlmTxtDraft>(
      `/api/v1/dcs-acs/projects/${projectId}/llm-txt/drafts/${draftId}`
    ),
  deleteLlmTxtDraft: (projectId: number, draftId: string | number) =>
    apiClient.delete<{ deleted: boolean; draft_id: string }>(
      `/api/v1/dcs-acs/projects/${projectId}/llm-txt/drafts/${draftId}`
    ),
  parseBotLogs: (projectId: number, logText: string) =>
    apiClient.post<{ provider: string; totals: Record<string, number>; total_hits: number; updated_at: string }>(
      `/api/v1/dcs-acs/projects/${projectId}/bot-logs/parse`,
      { log_text: logText }
    ),
  coreWebVitalsSummary: (projectId: number) =>
    apiClient.get<{ project_id: number; updated_at: string; metrics: Record<string, unknown> }>(
      `/api/v1/visual-health/projects/${projectId}/core-web-vitals`
    ),
  screenshotSummary: (projectId: number) =>
    apiClient.get<ScreenshotStats | ScreenshotStatsApiResponse>(
      `/api/v1/visual-health/projects/${projectId}/screenshots/stats`
    ),
  pageScreenshots: (projectId: number, pageId: number, includeInsights = true) =>
    apiClient.get<PageScreenshotsApiResponse>(
      `/api/v1/visual-health/projects/${projectId}/pages/${pageId}/screenshots`,
      { params: { include_ai_insights: includeInsights } }
    ),
  crawledPages: (
    projectId: number,
    params?: {
      limit?: number;
      offset?: number;
      search?: string;
      status_code?: number;
    }
  ) =>
    apiClient.get<CrawledPagesListResponse>(
      `/api/v1/dcs-acs/projects/${projectId}/crawled-pages`,
      { params }
    ),
  onPageCheck: (projectId: number, payload: OnPageCheckPayload) =>
    apiClient.post<OnPageCheckResponse>(
      `/api/v1/dcs-acs/projects/${projectId}/on-page-check`,
      payload
    ),
  bulkPageScreenshots: (projectId: number, pageIds: number[], screenshotTypes?: string[]) =>
    apiClient.get<BulkPageScreenshotsApiResponse>(
      `/api/v1/visual-health/projects/${projectId}/pages/screenshots/bulk`,
      {
        params: {
          page_ids: pageIds,
          ...(screenshotTypes && screenshotTypes.length > 0 ? { screenshot_types: screenshotTypes } : {}),
        },
      }
    ),
  visualHealthSummary: async (projectId: number): Promise<VisualHealthSummary> => {
    const timestamp = new Date().toISOString();
    const summary: VisualHealthSummary = {
      project_id: projectId,
      core_web_vitals: null,
      screenshot_stats: null,
      last_refreshed_at: timestamp,
      has_data: false,
    };

    const [coreWebVitalsResult, screenshotStatsResult] = await Promise.allSettled([
      apiClient.get<CoreWebVitalsResponse>(
        `/api/v1/dcs-acs/projects/${projectId}/performance/core-web-vitals`
      ),
      apiClient.get<ScreenshotStats | ScreenshotStatsApiResponse>(
        `/api/v1/visual-health/projects/${projectId}/screenshots/stats`
      ),
    ]);

    let coreError: string | undefined;
    let screenshotError: string | undefined;

    if (coreWebVitalsResult.status === 'fulfilled') {
      summary.core_web_vitals = coreWebVitalsResult.value.data ?? null;
    } else if (!isNotFoundError(coreWebVitalsResult.reason)) {
      coreError = extractErrorMessage(coreWebVitalsResult.reason, 'Unable to load Core Web Vitals');
    }

    if (screenshotStatsResult.status === 'fulfilled') {
      const payload = screenshotStatsResult.value.data;
      if (payload && typeof payload === 'object' && 'data' in payload) {
        summary.screenshot_stats = (payload as ScreenshotStatsApiResponse).data ?? null;
      } else {
        summary.screenshot_stats = (payload as ScreenshotStats) ?? null;
      }
    } else if (!isNotFoundError(screenshotStatsResult.reason)) {
      screenshotError = extractErrorMessage(screenshotStatsResult.reason, 'Unable to load screenshot statistics');
    }

    const errors: VisualHealthSummary['errors'] = {};
    if (coreError) {
      errors.core_web_vitals = coreError;
    }
    if (screenshotError) {
      errors.screenshot_stats = screenshotError;
    }
    if (errors && Object.keys(errors).length > 0) {
      summary.errors = errors;
    }

    summary.has_data = Boolean(summary.core_web_vitals || summary.screenshot_stats);

    if (!summary.has_data && (coreError || screenshotError)) {
      throw new Error(coreError || screenshotError || 'Unable to load visual health summary');
    }

    return summary;
  },
};
