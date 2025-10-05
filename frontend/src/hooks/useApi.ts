import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { 
  Project, 
  DcsSummary, 
  DcsIssuesResponse, 
  CreditBalance, 
  User,
  DcsIssueDetail,
  CreditLedgerEntry,
  CreditPack,
  PaymentGatewaysResponse,
  ReserveResponse,
  ReservationMutationResponse,
  ConsumeResponse,
  StartTrackingRequest,
  UpdateTrackingRequest,
  TrackedKeywordsResponse,
  RankingHistoryResponse,
  KeywordCompetitorsResponse,
  RankTrackerStatsResponse,
  GscTopKeywordsResponse,
  ReportingListResponse,
  ReportingSummary,
  ContentRepurposingJobCreate,
  ContentRepurposingJobResponse,
  CreditEstimateRequest,
} from '@/lib/api';
import type {
  MarketAnalysisRequest,
  MarketAnalysisSummary,
  MarketAnalysisDetail,
  MarketAnalysisProgress,
} from '@/lib/api';
import type {
  VisualHealthSummary,
  PageScreenshotsData,
  BulkPageScreenshotsData,
  ScreenshotStats,
  OnPageCheckPayload,
  OnPageCheckResponse,
} from '@/lib/api/dcs';
import type { CrawledPagesListResponse } from '@/lib/api';

// Typed selector helper that works for AxiosResponse<T> and { data: T }
const selectData = <T>(response: { data: T }) => response.data;
import { mockApi } from '@/lib/mockApi';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
import { ensureAllowed } from '@/lib/rateLimit';
import { queryKeys } from '@/lib/queryKeys';
import {
  NOTIFICATIONS_POLL_MS,
  MARKET_EXPLORER_PROGRESS_MS,
  RATE_LIMIT_PAYMENT_MAX,
  RATE_LIMIT_PAYMENT_WINDOW_MS,
  RATE_LIMIT_RANK_MAX,
  RATE_LIMIT_RANK_WINDOW_MS,
} from '@/lib/constants';
// Re-exports for modularized hooks
export * from './usePayments';
export * from './useScans';

const USE_MOCK = (process.env.NEXT_PUBLIC_USE_MOCK_APIS || 'false').toLowerCase() === 'true';

const unwrapSuccessEnvelope = <T>(payload: T | { data?: T }): T => {
  if (payload && typeof payload === 'object' && 'data' in payload) {
    const data = (payload as { data?: T }).data;
    return (data ?? (payload as unknown as T)) as T;
  }
  return payload as T;
};

// Auth hooks
export const useLogin = () => {
  return useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) => {
      const safeEmail = sanitizeText(email, 256);
      const safePassword = sanitizeText(password, 512);
      if (!isNonEmpty(safeEmail) || !isNonEmpty(safePassword)) {
        throw new Error('Email and password are required');
      }
      return api.auth.login(safeEmail, safePassword);
    },
  });
};

export const useRunOnPageCheck = () => {
  return useMutation({
    mutationFn: async ({
      projectId,
      payload,
    }: {
      projectId: number;
      payload: OnPageCheckPayload;
    }): Promise<OnPageCheckResponse> => {
      const response = await api.dcs.onPageCheck(projectId, payload);
      return unwrapSuccessEnvelope<OnPageCheckResponse>(response.data);
    },
  });
};

export const useCancelScan = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId }: { projectId: number; scanId: string }) =>
      api.scans.cancel(projectId, scanId),
  });
};

// DCS/ACS additions
export const useACSOverview = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'overview', projectId],
    queryFn: () => api.dcs.acsOverview(projectId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!projectId,
  });
};

export const useACSRecommendations = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'recommendations', projectId],
    queryFn: () => api.dcs.acsRecommendations(projectId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!projectId,
  });
};

export const useCoreWebVitals = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'performance', 'core-web-vitals', projectId],
    queryFn: () => api.dcs.coreWebVitals(projectId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!projectId,
  });
};

export const useVisualHealthSummary = (
  projectId: number,
  options?: { enabled?: boolean; refetchIntervalMs?: number }
) => {
  return useQuery<VisualHealthSummary>({
    queryKey: ['dcs', 'visual-health', 'summary', projectId],
    queryFn: () => api.dcs.visualHealthSummary(projectId),
    enabled: options?.enabled ?? !!projectId,
    refetchInterval: options?.refetchIntervalMs,
  });
};

export const useScreenshotSummary = (
  projectId: number,
  options?: { enabled?: boolean; refetchIntervalMs?: number }
) => {
  return useQuery<ScreenshotStats | null>({
    queryKey: ['dcs', 'visual-health', 'screenshots', 'summary', projectId],
    queryFn: async () => {
      const resp = await api.dcs.screenshotSummary(projectId);
      return unwrapSuccessEnvelope<ScreenshotStats | null>(resp.data ?? null);
    },
    enabled: options?.enabled ?? !!projectId,
    refetchInterval: options?.refetchIntervalMs,
  });
};

export const useProjectScreenshots = (
  projectId: number,
  pageId?: number,
  options?: { includeAiInsights?: boolean; enabled?: boolean; refetchOnMount?: boolean }
) => {
  const includeAi = options?.includeAiInsights ?? true;
  return useQuery<PageScreenshotsData | null>({
    queryKey: ['dcs', 'visual-health', 'screenshots', projectId, pageId, includeAi],
    queryFn: async () => {
      if (!pageId) {
        return null;
      }
      const resp = await api.dcs.pageScreenshots(projectId, pageId, includeAi);
      return unwrapSuccessEnvelope<PageScreenshotsData | null>(resp.data ?? null);
    },
    enabled: (options?.enabled ?? true) && !!projectId && !!pageId,
    refetchOnMount: options?.refetchOnMount,
  });
};

export const useCrawledPages = (
  projectId: number,
  params?: { limit?: number; offset?: number; search?: string; status_code?: number },
  options?: { enabled?: boolean }
) => {
  return useQuery<CrawledPagesListResponse>({
    queryKey: ['dcs', 'crawled-pages', projectId, params],
    queryFn: async () => {
      const response = await api.dcs.crawledPages(projectId, params);
      return response.data;
    },
    enabled: (options?.enabled ?? true) && !!projectId,
  });
};

export const useBulkProjectScreenshots = () => {
  return useMutation({
    mutationFn: async ({
      projectId,
      pageIds,
      screenshotTypes,
    }: {
      projectId: number;
      pageIds: number[];
      screenshotTypes?: string[];
    }): Promise<BulkPageScreenshotsData> => {
      const resp = await api.dcs.bulkPageScreenshots(projectId, pageIds, screenshotTypes);
      return unwrapSuccessEnvelope<BulkPageScreenshotsData>(resp.data);
    },
  });
};

export const useRegister = () => {
  return useMutation({
    mutationFn: ({ email, password, full_name }: { email: string; password: string; full_name?: string }) =>
      api.auth.register(email, password, full_name),
  });
};

// User hooks
export const useUser = () => {
  return useQuery({
    queryKey: ['user', 'me'],
    queryFn: () => api.users.me(),
    select: selectData<User>,
  });
};

export const useUpdateUser = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (userData: Partial<User>) => api.users.updateMe(userData),
    onSuccess: (data) => {
      queryClient.setQueryData(['user', 'me'], data);
    },
  });
};

// Project hooks
export const useProjects = (includeArchived = false) => {
  return useQuery({
    queryKey: ['projects', includeArchived],
    queryFn: () => api.projects.list(includeArchived),
    select: selectData<Project[]>,
  });
};


export const useProject = (projectId: number, options?: { enabled?: boolean }) => {
  return useQuery({
    queryKey: ['projects', projectId, { mock: USE_MOCK }],
    queryFn: async () => {
      // SECURITY: Always check authentication even in mock mode
      if (typeof window !== 'undefined') {
        const token = localStorage.getItem('auth_token');
        if (!token) {
          throw new Error('Authentication required');
        }
      }

      if (USE_MOCK) {
        type MockProjectResponse = { success: boolean; data: Project; error?: string };
        const res = await mockApi.getProject(String(projectId)) as MockProjectResponse;
        if (res.success === false) {
          throw new Error(res.error || 'Failed to fetch project');
        }
        return { data: res.data };
      }
      return api.projects.get(projectId);
    },
    select: selectData<Project>,
    enabled: options?.enabled ?? !!projectId,
  });
};

export const useCreateProject = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (payload: { name: string; primary_domain: string }) => {
      const safeName = sanitizeText(payload.name, 128);
      if (!isNonEmpty(safeName)) throw new Error('Project name is required');
      const primary = sanitizeText(payload.primary_domain, 255);
      if (!isNonEmpty(primary)) throw new Error('Primary domain is required');
      return api.projects.create({ name: safeName, primary_domain: primary });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
};

export const useUpdateProject = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ projectId, name }: { projectId: number; name: string }) => {
      const safeName = sanitizeText(name, 128);
      if (!isNonEmpty(safeName)) throw new Error('Project name is required');
      return api.projects.update(projectId, safeName);
    },
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
      queryClient.setQueryData(['projects', variables.projectId], data);
    },
  });
};

export const useArchiveProject = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (projectId: number) => api.projects.archive(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
};

export const useValidateDomain = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: { primary_domain?: string; method?: 'auto' | 'dns' | 'http' | 'ssl' | 'content' } }) =>
      api.projects.validateDomain(projectId, data),
    onSuccess: (_data, { projectId }) => {
      queryClient.invalidateQueries({ queryKey: ['projects', projectId] });
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
};

export const useProjectSettings = (projectId: number) => {
  return useQuery({
    queryKey: ['projects', 'settings', projectId],
    queryFn: () => api.projects.getSettings(projectId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!projectId,
  });
};

export const useUpdateProjectSettings = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, settings }: { projectId: number; settings: Record<string, unknown> }) =>
      api.projects.updateSettings(projectId, settings),
    onSuccess: (_data, { projectId }) => {
      queryClient.invalidateQueries({ queryKey: ['projects', 'settings', projectId] });
    },
  });
};

export const useDomainValidationLatest = (projectId: number) => {
  return useQuery({
    queryKey: ['projects', 'domain-validation', 'latest', projectId],
    queryFn: async () => {
      try {
        return await api.projects.getDomainValidationLatest(projectId);
      } catch (e: unknown) {
        const status = (e as { response?: { status?: number } })?.response?.status ?? (e as { status?: number })?.status;
        if (status === 404) {
          // Gracefully handle missing validation record
          return { data: { status: 'unknown' } } as { data: { status: string } };
        }
        throw e;
      }
    },
    select: (response: { data: { status: string; [k: string]: unknown } }) => response.data,
    enabled: !!projectId,
  });
};

// Import/Export hooks for Projects
export const useImportProjects = () => {
  return useMutation({
    mutationFn: (file: File) => api.projects.importProjects(file),
  });
};

export const useExportProjects = () => {
  return useMutation({
    mutationFn: (params: { include_archived?: boolean }) => api.projects.exportProjects(params),
  });
};

// Scan hooks moved to './useScans'

// DCS Results hooks
export const useLatestScanSummary = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'summary', 'latest', projectId],
    queryFn: async () => {
      try {
        return await api.dcs.latestSummary(projectId);
      } catch (e: unknown) {
        // If project not found or user has no access, surface an empty-like response
        const status = (e as { response?: { status?: number } })?.response?.status ?? (e as { status?: number })?.status;
        if (status === 404) {
          const now = new Date().toISOString();
          return {
            data: {
              scan_id: 'not_found',
              project_id: projectId,
              scan_type: 'unknown',
              status: 'not_found',
              created_at: now,
              completed_at: null,
              dcs_scores: { overall_score: 0, trend: 'stable', pillars: [], catalog_version: 'n/a', catalog_checksum: 'n/a' },
              freshness_map: { fresh_percent: 0, stale_percent: 0, degraded_percent: 0, unavailable_percent: 100 },
              cost_summary: { credits_spent: 0, credits_saved: 0, api_calls_made: 0, cache_hits: 0 },
              total_issues: 0,
              critical_issues: 0,
              pages_analyzed: 0,
            } as unknown as DcsSummary,
          };
        }
        throw e;
      }
    },
    select: selectData<DcsSummary>,
    enabled: !!projectId,
  });
};

export const useLatestDCSIssues = (projectId: number, params?: Record<string, unknown>) => {
  return useQuery({
    queryKey: ['dcs', 'issues', 'latest', projectId, params],
    queryFn: async () => {
      try {
        // Get latest scan summary to determine scan_id
        const summaryResp = await api.dcs.latestSummary(projectId);
        const scanId = String(summaryResp.data?.scan_id ?? '');
        if (!scanId || scanId === 'not_found') {
          return { scan_id: '', total_count: 0, page: 1, page_size: 20, issues: [], applied_filters: {} } as unknown as DcsIssuesResponse;
        }
        // Fetch issues for that scan
        const issuesResp = await api.dcs.scanIssues(String(scanId), projectId, params);
        return issuesResp.data;
      } catch (e: unknown) {
        const status = (e as { response?: { status?: number } })?.response?.status ?? (e as { status?: number })?.status;
        if (status === 404) {
          return { scan_id: '', total_count: 0, page: 1, page_size: 20, issues: [], applied_filters: {} } as unknown as DcsIssuesResponse;
        }
        throw e;
      }
    },
    enabled: !!projectId,
    refetchOnWindowFocus: false,
  });
};

export const useScanSummary = (
  scanId: string,
  projectId: number,
  options?: { enabled?: boolean }
) => {
  return useQuery({
    queryKey: ['dcs', 'summary', { scanId, projectId }],
    queryFn: () => api.dcs.scanSummary(scanId, projectId),
    select: selectData<DcsSummary>,
    enabled: options?.enabled ?? !!(scanId && projectId),
  });
};

export const useScanIssues = (scanId: string, projectId: number, params?: Record<string, unknown>) => {
  return useQuery({
    queryKey: ['dcs', 'issues', { scanId, projectId, params }],
    queryFn: () => api.dcs.scanIssues(scanId, projectId, params),
    select: selectData<DcsIssuesResponse>,
    enabled: !!(scanId && projectId),
  });
};

export const useVirtualizedIssues = (
  scanId: string,
  projectId: number,
  params?: { page?: number; page_size?: number; pillar?: string; severity?: string; freshness_state?: string; sort_by?: string; sort_order?: 'asc' | 'desc' }
) => {
  return useQuery({
    queryKey: ['dcs', 'issues', 'virtualized', { scanId, projectId, params }],
    queryFn: () => api.dcs.virtualizedIssues(scanId, projectId, params),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!(scanId && projectId),
  });
};

export const useIssueChips = (scanId: string, projectId: number, issueId: string) => {
  return useQuery({
    queryKey: ['dcs', 'issues', 'chips', { scanId, projectId, issueId }],
    queryFn: () => api.dcs.issueChips(scanId, projectId, issueId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!(scanId && projectId && issueId),
  });
};

export const useBulkActionPreview = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId, actionId, issueIds }: { projectId: number; scanId: string; actionId: string; issueIds: string[] }) =>
      api.dcs.bulkActionPreview(projectId, scanId, actionId, issueIds),
  });
};

export const useExecuteBulkAction = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId, actionId, issueIds, action_params }: { projectId: number; scanId: string; actionId: string; issueIds: string[]; action_params?: Record<string, unknown> }) =>
      api.dcs.executeBulkAction(projectId, scanId, actionId, { issue_ids: issueIds, action_params }),
  });
};

// llm.txt generator
export const useGenerateLlmTxt = () => {
  return useMutation({
    mutationFn: ({ projectId, domain }: { projectId: number; domain?: string }) =>
      api.dcs.generateLlmTxt(projectId, domain),
  });
};

// AI bot logs parser
export const useParseBotLogs = () => {
  return useMutation({
    mutationFn: ({ projectId, logText }: { projectId: number; logText: string }) =>
      api.dcs.parseBotLogs(projectId, logText),
  });
};

// Evidence hooks
export const useIssueDetail = () => {
  return useMutation({
    mutationFn: async ({ projectId, issueId }: { projectId: number; issueId: string }): Promise<DcsIssueDetail> => {
      const resp = await api.dcs.issueDetail(projectId, issueId);
      return resp.data; // Already mapped by the API layer
    },
  });
};

export const useIssueEvidence = () => {
  return useMutation({
    mutationFn: ({ projectId, issueId, types }: { projectId: number; issueId: string; types?: string[] }) =>
      api.dcs.issueEvidence(projectId, issueId, types),
  });
};

// Credits hooks
export const useCreditBalance = () => {
  return useQuery({
    queryKey: queryKeys.credits.balance,
    queryFn: () => api.credits.balance(),
    select: selectData<CreditBalance>,
  });
};

export const useCreditLedger = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: queryKeys.credits.ledger({ skip, limit }),
    queryFn: () => api.credits.ledger(skip, limit),
    select: selectData<CreditLedgerEntry[]>,
  });
};

// Credit reservation hooks
export const useReserveCredits = () => {
  const queryClient = useQueryClient();
  return useMutation<ReserveResponse, unknown, { reservation_key: string; amount: number; ttl_seconds?: number; meta?: Record<string, unknown> }>({
    mutationFn: async (payload) => {
      const res = await api.credits.reserve(payload);
      return res.data as ReserveResponse;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useCommitCredits = () => {
  const queryClient = useQueryClient();
  return useMutation<ReservationMutationResponse, unknown, { reservation_key: string; amount?: number | null }>({
    mutationFn: async (payload) => {
      const res = await api.credits.commit(payload);
      return res.data as ReservationMutationResponse;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useRefundCredits = () => {
  const queryClient = useQueryClient();
  return useMutation<ReservationMutationResponse, unknown, { reservation_key: string; amount?: number | null }>({
    mutationFn: async (payload) => {
      const res = await api.credits.refund(payload);
      return res.data as ReservationMutationResponse;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useConsumeCredits = () => {
  const queryClient = useQueryClient();
  return useMutation<ConsumeResponse, unknown, { amount: number; description?: string }>({
    mutationFn: async (payload) => {
      const res = await api.credits.consume(payload);
      return res.data as ConsumeResponse;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

// Credit Packs hooks
export const useCreditPacks = (onlyActive = true) => {
  return useQuery({
    queryKey: ['credit-packs', { onlyActive }],
    queryFn: () => api.creditPacks.list(onlyActive),
    select: selectData<CreditPack[]>,
  });
};

// Payment hooks
export const useCreatePaymentOrder = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (orderData: Record<string, unknown>) => withErrorHandling(async () => {
      ensureAllowed('payments:createOrder', RATE_LIMIT_PAYMENT_MAX, RATE_LIMIT_PAYMENT_WINDOW_MS);
      return api.payments.createOrder(orderData);
    })(),
    onSuccess: () => {
      // Invalidate credit-related queries after successful payment
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useVerifyPayment = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ gateway, data }: { gateway: string; data: Record<string, unknown> }) =>
      withErrorHandling(async () => {
        ensureAllowed('payments:verify', RATE_LIMIT_PAYMENT_MAX, RATE_LIMIT_PAYMENT_WINDOW_MS);
        return api.payments.verify(gateway, data);
      })(),
    onSuccess: () => {
      // Invalidate credit-related queries after successful verification
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const usePaymentGateways = () => {
  return useQuery({
    queryKey: ['payments', 'gateways'],
    queryFn: () => api.payments.gateways(),
    select: selectData<PaymentGatewaysResponse>,
  });
};

// Notifications hooks
export const useNotificationsList = (params?: { project_id?: number; unread_only?: boolean; limit?: number; offset?: number }, options?: { refetchIntervalMs?: number; enabled?: boolean }) => {
  return useQuery({
    queryKey: ['notifications', 'list', params],
    queryFn: () => api.notifications.list(params),
    select: selectData<import('../lib/api').NotificationListResponse>,
    refetchInterval: options?.refetchIntervalMs ?? NOTIFICATIONS_POLL_MS,
    enabled: options?.enabled ?? true,
  });
};

export const useUnreadNotificationsCount = (project_id?: number, options?: { refetchIntervalMs?: number; enabled?: boolean }) => {
  return useQuery({
    queryKey: ['notifications', 'unread-count', project_id],
    queryFn: () => api.notifications.unreadCount(project_id),
    select: selectData<import('../lib/api').UnreadCount>,
    refetchInterval: options?.refetchIntervalMs ?? NOTIFICATIONS_POLL_MS,
    enabled: options?.enabled ?? true,
  });
};

export const useMarkAllNotificationsRead = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ project_id }: { project_id?: number }) => api.notifications.markAllRead(project_id),
    onSuccess: (_res, vars) => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count', vars?.project_id] });
    }
  });
};

export const useMarkNotificationsRead = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (notification_ids: number[]) => api.notifications.markRead(notification_ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] });
    }
  });
};

// Rank Tracker hooks
export const useStartTrackingKeyword = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: StartTrackingRequest }) =>
      withErrorHandling(async () => {
        ensureAllowed('rank:track', RATE_LIMIT_RANK_MAX, RATE_LIMIT_RANK_WINDOW_MS);
        return api.rankTracker.startTracking(projectId, data);
      })(),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'keywords', variables.projectId] });
      queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'stats', variables.projectId] });
    },
  });
};

export const useTrackedKeywords = (
  projectId: number,
  params?: { status?: string; search_engine?: string; limit?: number; offset?: number }
) => {
  return useQuery({
    queryKey: ['rank-tracker', 'keywords', projectId, params],
    queryFn: () => api.rankTracker.list(projectId, params),
    select: selectData<TrackedKeywordsResponse>,
    enabled: !!projectId,
  });
};

export const useUpdateTrackedKeyword = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ keywordId, data }: { keywordId: number; data: UpdateTrackingRequest }) =>
      api.rankTracker.update(keywordId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rank-tracker'] });
    },
  });
};

export const useDeleteTrackedKeyword = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (keywordId: number) => api.rankTracker.delete(keywordId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rank-tracker'] });
    },
  });
};

export const useRankingHistory = (keywordId: number, params?: { days?: number; include_competitors?: boolean }) => {
  return useQuery({
    queryKey: ['rank-tracker', 'history', keywordId, params],
    queryFn: () => api.rankTracker.history(keywordId, params),
    select: selectData<RankingHistoryResponse>,
    enabled: !!keywordId,
  });
};

export const useKeywordCompetitors = (keywordId: number, limit = 10) => {
  return useQuery({
    queryKey: ['rank-tracker', 'competitors', keywordId, { limit }],
    queryFn: () => api.rankTracker.competitors(keywordId, limit),
    select: selectData<KeywordCompetitorsResponse>,
    enabled: !!keywordId,
  });
};

export const useRankTrackerStats = (projectId: number) => {
  return useQuery({
    queryKey: ['rank-tracker', 'stats', projectId],
    queryFn: () => api.rankTracker.stats(projectId),
    select: selectData<RankTrackerStatsResponse>,
    enabled: !!projectId,
  });
};

export const useManualRankCheck = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (keywordId: number) => api.rankTracker.check(keywordId),
    onSuccess: (_data, keywordId) => {
      // Invalidate relevant queries so UI refreshes
      queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'history', keywordId] });
      queryClient.invalidateQueries({ queryKey: ['rank-tracker'] });
    },
  });
};

export const useBulkRankCheck = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (keywordIds: number[]) => api.rankTracker.bulkCheck(keywordIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rank-tracker'] });
    },
  });
};

// GSC hooks
export const useGscTopKeywords = (projectId: number, days = 28, limit = 10) => {
  return useQuery({
    queryKey: ['gsc', 'top-keywords', projectId, { days, limit }],
    queryFn: () => api.gsc.topKeywords(projectId, days, limit),
    select: selectData<GscTopKeywordsResponse>,
    enabled: !!projectId,
  });
};

// Market Explorer hooks
export const useCreateMarketAnalysis = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ projectId, data }: { projectId: number; data: MarketAnalysisRequest }) => {
      const resp = await api.marketExplorer.createAnalysis(projectId, data);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'analyses'] });
    },
  });
};

export const useMarketAnalyses = (params?: { project_id?: number; status?: import('../lib/api').MarketAnalysisStatus; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['marketExplorer', 'analyses', params],
    queryFn: async () => {
      const resp = await api.marketExplorer.listAnalyses(params);
      return resp.data as MarketAnalysisSummary[];
    },
  });
};

export const useMarketAnalysisDetail = (explorerId?: string) => {
  return useQuery({
    queryKey: ['marketExplorer', 'analysis', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.getAnalysis(explorerId as string);
      return resp.data as MarketAnalysisDetail;
    },
    enabled: !!explorerId,
  });
};

export const useMarketAnalysisProgress = (explorerId?: string, options?: { enabled?: boolean; refetchIntervalMs?: number }) => {
  return useQuery({
    queryKey: ['marketExplorer', 'progress', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.getProgress(explorerId as string);
      return resp.data as MarketAnalysisProgress;
    },
    enabled: options?.enabled ?? !!explorerId,
    refetchInterval: options?.refetchIntervalMs ?? MARKET_EXPLORER_PROGRESS_MS,
  });
};

export const useReanalyzeMarketAnalysis = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ explorerId }: { explorerId: string }) => {
      const resp = await api.marketExplorer.reanalyze(explorerId);
      return resp.data;
    },
    onSuccess: (_data, variables) => {
      // Refresh detail and progress for this analysis
      queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'analysis', variables.explorerId] });
      queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'progress', variables.explorerId] });
      queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'analyses'] });
    },
  });
};

// Market Explorer — Competitors
export const useAddCompetitorAnalysis = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ explorerId, competitor_name, website_url, analysis_depth }: { explorerId: string; competitor_name: string; website_url?: string; analysis_depth?: 'basic' | 'standard' | 'comprehensive' }) => {
      const resp = await api.marketExplorer.addCompetitor(explorerId, { competitor_name, website_url, analysis_depth });
      return resp.data;
    },
    onSuccess: (_res, vars) => {
      // Refresh competitor map for this explorer
      queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'competitors', 'map', vars.explorerId] });
    },
  });
};

export const useCompetitorMap = (explorerId?: string) => {
  return useQuery({
    queryKey: ['marketExplorer', 'competitors', 'map', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.competitorMap(explorerId as string);
      return resp.data as { title: string; competitors: Record<string, unknown>[]; chart_config: Record<string, unknown>; insights: string[] };
    },
    enabled: !!explorerId,
  });
};

// Market Explorer — Trends
export const useMarketTrends = (explorerId?: string) => {
  return useQuery({
    queryKey: ['marketExplorer', 'trends', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.trends(explorerId as string);
      return resp.data as { title?: string; trends?: Array<Record<string, unknown>>; chart_config?: Record<string, unknown>; insights?: string[] };
    },
    enabled: !!explorerId,
  });
};

// Market Explorer — Opportunities
export const useMarketOpportunities = (explorerId?: string) => {
  return useQuery({
    queryKey: ['marketExplorer', 'opportunities', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.opportunities(explorerId as string);
      return resp.data as { title?: string; opportunities?: Array<Record<string, unknown>>; chart_config?: Record<string, unknown>; insights?: string[] };
    },
    enabled: !!explorerId,
  });
};

export const useReportingSummary = () => {
  return useQuery({
    queryKey: ['reporting', 'summary'],
    queryFn: () => api.reporting.summary(),
    select: selectData<ReportingSummary>,
  });
};

// Dev Status
export const useDevStatus = () => {
  return useQuery({
    queryKey: ['devStatus'],
    queryFn: async () => {
      const resp = await api.devStatus.status();
      return resp.data;
    },
  });
};

// AI Writer Studio hooks
export const useCreateWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: import('../lib/api').WritingSessionCreate) => {
      const resp = await api.aiWriter.createSession(data);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useWriterSessions = (params?: { project_id?: number; content_type?: string; status?: string; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['writerSessions', params],
    queryFn: async () => {
      const resp = await api.aiWriter.listSessions(params);
      return resp.data;
    },
  });
};

export const useWriterSession = (sessionId: string) => {
  return useQuery({
    queryKey: ['writerSession', sessionId],
    queryFn: async () => {
      const resp = await api.aiWriter.getSession(sessionId);
      return resp.data;
    },
    enabled: !!sessionId,
  });
};

export const useUpdateWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ sessionId, data }: { sessionId: string; data: import('../lib/api').WritingSessionUpdate }) => {
      const resp = await api.aiWriter.updateSession(sessionId, data);
      return resp.data;
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['writerSession', data.id], data);
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useDeleteWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (sessionId: string) => {
      await api.aiWriter.deleteSession(sessionId);
      return sessionId;
    },
    onSuccess: (sessionId) => {
      queryClient.removeQueries({ queryKey: ['writerSession', sessionId] });
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useAIWriterAssist = () => {
  return useMutation({
    mutationFn: async ({ sessionId, request }: { sessionId: string; request: import('../lib/api').AIAssistanceRequest }) => {
      const resp = await api.aiWriter.getAIAssistance(sessionId, request);
      return resp.data;
    },
  });
};

export const useScoreContent = () => {
  return useMutation({
    mutationFn: async ({ sessionId, request }: { sessionId: string; request: import('../lib/api').ContentScoreRequest }) => {
      const resp = await api.aiWriter.scoreContent(sessionId, request);
      return resp.data;
    },
  });
};

export const useWriterVersions = (sessionId: string, limit?: number) => {
  return useQuery({
    queryKey: ['writerVersions', sessionId, limit],
    queryFn: async () => {
      const resp = await api.aiWriter.getVersions(sessionId, limit);
      return resp.data;
    },
    enabled: !!sessionId,
  });
};

export const useWriterTemplates = (params?: { content_type?: string; category?: string; public_only?: boolean }) => {
  return useQuery({
    queryKey: ['writerTemplates', params],
    queryFn: async () => {
      const resp = await api.aiWriter.listTemplates(params);
      return resp.data;
    },
  });
};

// Reporting lists
export const useUserReportsList = (page = 1, page_size = 20) => {
  return useQuery<ReportingListResponse>({
    queryKey: ['reporting', 'list', 'user', { page, page_size }],
    queryFn: async () => {
      const resp = await api.reporting.list({ limit: page_size, offset: (page - 1) * page_size });
      const data = resp.data; // ReportsListResponse
      return {
        items: (data.reports || []).map((r) => ({
          id: Number(r.id),
          name: r.title,
          status: r.status,
          updated_at: r.updated_at,
        })),
        total: data.total,
        page,
        page_size,
      } as ReportingListResponse;
    },
  });
};

export const useReportingListProject = (projectId: number, page = 1, page_size = 20) => {
  return useQuery<ReportingListResponse>({
    queryKey: ['reporting', 'project', projectId, page, page_size],
    queryFn: async () => {
      const resp = await api.reporting.list({ project_id: projectId, limit: page_size, offset: (page - 1) * page_size });
      const data = resp.data; // ReportsListResponse
      return {
        items: (data.reports || []).map((r) => ({
          id: Number(r.id),
          name: r.title,
          status: r.status,
          updated_at: r.updated_at,
        })),
        total: data.total,
        page,
        page_size,
      } as ReportingListResponse;
    },
    enabled: !!projectId,
  });
};

export const useReportDetail = (reportId: string) => {
  return useQuery({
    queryKey: ['reporting', 'detail', reportId],
    queryFn: () => api.reporting.detail(reportId),
    select: selectData,
    enabled: !!reportId,
  });
};

// Template management hooks
export const useReportTemplates = (params?: { content_type?: string; category?: string; public_only?: boolean; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['reporting', 'templates', params],
    queryFn: () => api.reporting.listTemplates(params),
    select: selectData as unknown as <T>(response: { data: T }) => T,
  });
};

export const useReportTemplate = (templateId: string) => {
  return useQuery({
    queryKey: ['reporting', 'template', templateId],
    queryFn: () => api.reporting.getTemplate(templateId),
    select: selectData as unknown as <T>(response: { data: T }) => T,
    enabled: !!templateId,
  });
};

export const useCreateReportTemplate = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: import('../lib/api').TemplateCreateRequest) => api.reporting.createTemplate(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reporting', 'templates'] });
    },
  });
};

export const useUpdateReportTemplate = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ templateId, data }: { templateId: string; data: import('../lib/api').TemplateUpdateRequest }) =>
      api.reporting.updateTemplate(templateId, data),
    onSuccess: (data) => {
      queryClient.setQueryData(['reporting', 'template', data.data.id], data);
      queryClient.invalidateQueries({ queryKey: ['reporting', 'templates'] });
    },
  });
};

export const useDeleteReportTemplate = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (templateId: string) => api.reporting.deleteTemplate(templateId),
    onSuccess: (_res, templateId) => {
      queryClient.removeQueries({ queryKey: ['reporting', 'template', templateId] });
      queryClient.invalidateQueries({ queryKey: ['reporting', 'templates'] });
    },
  });
};

// Content Repurpose hooks
export const useContentRepurposeJobs = (projectId: number, params?: { limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentRepurpose', 'jobs', projectId, params],
    queryFn: () => api.contentRepurpose.listJobs(projectId, params),
    select: selectData<ContentRepurposingJobResponse[]>,
    enabled: !!projectId,
  });
};

export const useContentRepurposeJob = (jobId: number) => {
  return useQuery({
    queryKey: ['contentRepurpose', 'job', jobId],
    queryFn: () => api.contentRepurpose.getJob(jobId),
    select: selectData<ContentRepurposingJobResponse>,
    enabled: !!jobId,
  });
};

export const useCreateContentRepurposeJob = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: ContentRepurposingJobCreate }) =>
      api.contentRepurpose.createJob(projectId, data),
    onSuccess: (response, { projectId }) => {
      // Invalidate jobs list for the project
      queryClient.invalidateQueries({ queryKey: ['contentRepurpose', 'jobs', projectId] });
      // Add the new job to cache
      queryClient.setQueryData(['contentRepurpose', 'job', response.data.id], response);
    },
  });
};

export const useEstimateRepurposeCredits = () => {
  return useMutation({
    mutationFn: (data: CreditEstimateRequest) => api.contentRepurpose.estimateCredits(data),
  });
};

// Asset Library hooks
export const useAssets = (params?: {
  project_id?: number;
  folder_id?: string;
  asset_type?: string;
  status?: string;
  search?: string;
  tags?: string; // comma separated
  favorites_only?: boolean;
  limit?: number;
  offset?: number;
}) => {
  return useQuery({
    queryKey: ['assetLibrary', 'assets', params],
    queryFn: () => api.assetLibrary.listAssets(params),
    select: selectData<import('../lib/api').AssetResponse[]>,
  });
};

export const useAsset = (assetId?: string) => {
  return useQuery({
    queryKey: ['assetLibrary', 'asset', assetId],
    queryFn: () => api.assetLibrary.getAsset(assetId as string),
    select: selectData<import('../lib/api').AssetResponse>,
    enabled: !!assetId,
  });
};

export const useUploadAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (form: FormData) => api.assetLibrary.upload(form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
    },
  });
};

export const useUpdateAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ assetId, data }: { assetId: string; data: Partial<{ title: string; description: string; alt_text: string; tags: string[]; folder_id?: string; is_favorite?: boolean }> }) =>
      api.assetLibrary.updateAsset(assetId, data),
    onSuccess: (_resp, { assetId }) => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'asset', assetId] });
    },
  });
};

export const useDeleteAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (assetId: string) => api.assetLibrary.deleteAsset(assetId),
    onSuccess: (_resp, assetId) => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
      queryClient.removeQueries({ queryKey: ['assetLibrary', 'asset', assetId] });
    },
  });
};

export const useListFolders = (params?: { project_id?: number; parent_id?: string }) => {
  return useQuery({
    queryKey: ['assetLibrary', 'folders', params],
    queryFn: () => api.assetLibrary.listFolders(params),
    select: selectData<import('../lib/api').FolderResponse[]>,
  });
};

export const useCreateFolder = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ data, project_id }: { data: { name: string; description?: string; color?: string; parent_id?: string }; project_id?: number }) =>
      api.assetLibrary.createFolder(data, project_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'folders'] });
    },
  });
};

export const useListCollections = (params?: { project_id?: number }) => {
  return useQuery({
    queryKey: ['assetLibrary', 'collections', params],
    queryFn: () => api.assetLibrary.listCollections(params),
    select: selectData<import('../lib/api').CollectionResponse[]>,
  });
};

export const useCreateCollection = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ data, project_id }: { data: { name: string; description?: string; is_public?: boolean }; project_id?: number }) =>
      api.assetLibrary.createCollection(data, project_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'collections'] });
    },
  });
};

// Content Planner hooks
export const useListPlanItems = (params?: { project_id?: number; status?: string; content_type?: string; start_date?: string; end_date?: string; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentPlanner', 'planItems', params],
    queryFn: async () => {
      const resp = await api.contentPlanner.listPlanItems(params);
      return resp.data as Array<{ id: string; title: string; content_type: string; status: string; scheduled_date?: string; due_date?: string; created_at: string }>; // minimal typing
    },
  });
};

export const useCreatePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: { title: string; content_type: string; project_id?: number; description?: string; scheduled_date?: string; due_date?: string; target_audience?: string; keywords?: string[]; channels?: string[]; priority?: string; estimated_hours?: number; assigned_to?: number }) => {
      const resp = await api.contentPlanner.createPlanItem(data);
      return resp.data;
    },
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
      if (variables.project_id) {
        queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems', { project_id: variables.project_id }] });
      }
    },
  });
};

export const useUpdatePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ itemId, data }: { itemId: string; data: Partial<{ title: string; description: string; status: string; scheduled_date: string; due_date: string; published_date: string; target_audience: string; keywords: string[]; channels: string[]; priority: string; estimated_hours: number; actual_hours: number; assigned_to: number; writer_session_id: string; social_campaign_id: string }> }) => {
      const resp = await api.contentPlanner.updatePlanItem(itemId, data);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
    },
  });
};

export const useDeletePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (itemId: string) => {
      await api.contentPlanner.deletePlanItem(itemId);
      return itemId;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
    },
  });
};

export const useCalendarView = (params?: { project_id?: number; start_date?: string; end_date?: string }) => {
  return useQuery({
    queryKey: ['contentPlanner', 'calendar', params],
    queryFn: async () => {
      const resp = await api.contentPlanner.getCalendarView(params);
      return resp.data as Array<{ id: string; title: string; content_type: string; status: string; scheduled_date?: string; due_date?: string }>; // minimal typing
    },
  });
};

// Content Audit hooks
export const useListContentAudits = (projectId?: number) => {
  return useQuery({
    queryKey: ['contentAudit', 'audits', projectId],
    queryFn: async () => {
      const resp = await api.contentAudit.listAudits(projectId as number);
      return resp.data as Array<{ id: number; audit_id?: string; project_id: number; status: string; progress_percentage?: number; created_at?: string }>;
    },
    enabled: !!projectId,
  });
};

export const useCreateContentAudit = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ projectId, data }: { projectId: number; data: { target_url?: string; seed_paths?: string[]; max_pages?: number; include_sitemap?: boolean } }) => {
      const resp = await api.contentAudit.createAudit(projectId, data);
      return resp.data;
    },
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({ queryKey: ['contentAudit', 'audits', variables.projectId] });
    },
  });
};

export const useContentAuditResults = (auditId?: number, params?: { limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentAudit', 'results', auditId, params],
    queryFn: async () => {
      const resp = await api.contentAudit.getResults(auditId as number, params);
      return resp.data as Array<Record<string, unknown>>;
    },
    enabled: !!auditId,
  });
};

export const useContentAuditInsights = (auditId?: number) => {
  return useQuery({
    queryKey: ['contentAudit', 'insights', auditId],
    queryFn: async () => {
      const resp = await api.contentAudit.getInsights(auditId as number);
      return resp.data as Array<Record<string, unknown>>;
    },
    enabled: !!auditId,
  });
};

// Content Benchmarking hooks
export const usePerformanceHub = (projectId?: number, params?: { time_period?: string; metrics?: string[] }) => {
  return useQuery({
    queryKey: ['contentBenchmarking', 'performanceHub', projectId, params],
    queryFn: async () => {
      const resp = await api.contentBenchmarking.performanceHub(projectId as number, params);
      return resp.data as Record<string, unknown>;
    },
    enabled: !!projectId,
  });
};

export const useContentGapAnalysis = (projectId?: number, params?: { competitor_domains?: string[]; keywords?: string[] }) => {
  return useQuery({
    queryKey: ['contentBenchmarking', 'gap', projectId, params],
    queryFn: async () => {
      const resp = await api.contentBenchmarking.contentGapAnalysis(projectId as number, params);
      return resp.data as Record<string, unknown>;
    },
    enabled: !!projectId,
  });
};

export const useSerpFeatures = (projectId?: number, params?: { keywords?: string[]; location?: string }) => {
  return useQuery({
    queryKey: ['contentBenchmarking', 'serp', projectId, params],
    queryFn: async () => {
      const resp = await api.contentBenchmarking.serpFeatures(projectId as number, params);
      return resp.data as Record<string, unknown>;
    },
    enabled: !!projectId,
  });
};

export const useCompetitorContent = (projectId?: number, params?: { competitor_domain: string; content_type?: string; limit?: number }) => {
  return useQuery({
    queryKey: ['contentBenchmarking', 'competitorContent', projectId, params],
    queryFn: async () => {
      const resp = await api.contentBenchmarking.competitorContent(projectId as number, params as { competitor_domain: string; content_type?: string; limit?: number });
      return resp.data as Record<string, unknown>;
    },
    enabled: !!projectId && !!params?.competitor_domain,
  });
};

export const useCompetitiveInsights = (projectId?: number, params?: { insight_types?: string[]; time_period?: string }) => {
  return useQuery({
    queryKey: ['contentBenchmarking', 'insights', projectId, params],
    queryFn: async () => {
      const resp = await api.contentBenchmarking.competitiveInsights(projectId as number, params);
      return resp.data as Record<string, unknown>;
    },
    enabled: !!projectId,
  });
};

// Budgets Dashboard hooks
import type { BudgetReservation } from '@/lib/api/budgets';

export const useBudgetReservations = (
  params?: { project_id?: number; status?: string; limit?: number; offset?: number },
  options?: { enabled?: boolean; refetchIntervalMs?: number }
) => {
  return useQuery({
    queryKey: ['budgets', 'reservations', params],
    queryFn: async () => {
      const resp = await api.budgets.listReservations(params);
      return resp.data as BudgetReservation[];
    },
    enabled: options?.enabled ?? true,
    refetchInterval: options?.refetchIntervalMs,
  });
};
