import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { DcsSummary, DcsIssuesResponse } from '@/lib/api';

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
            } as DcsSummary,
          };
        }
        throw e;
      }
    },
    select: (response: { data: DcsSummary }) => response.data,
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
          return { scan_id: '', total_count: 0, page: 1, page_size: 20, issues: [], applied_filters: {} } as DcsIssuesResponse;
        }
        // Fetch issues for that scan
        const issuesResp = await api.dcs.scanIssues(String(scanId), projectId, params);
        return issuesResp.data;
      } catch (e: unknown) {
        const status = (e as { response?: { status?: number } })?.response?.status ?? (e as { status?: number })?.status;
        if (status === 404) {
          return { scan_id: '', total_count: 0, page: 1, page_size: 20, issues: [], applied_filters: {} } as DcsIssuesResponse;
        }
        throw e;
      }
    },
    enabled: !!projectId,
    refetchOnWindowFocus: false,
  });
};

export const useScanSummary = (scanId: string, projectId: number, options?: { enabled?: boolean }) => {
  return useQuery({
    queryKey: ['dcs', 'summary', { scanId, projectId }],
    queryFn: () => api.dcs.scanSummary(scanId, projectId),
    select: (response: { data: DcsSummary }) => response.data,
    enabled: options?.enabled ?? !!(scanId && projectId),
  });
};

export const useScanIssues = (scanId: string, projectId: number, params?: Record<string, unknown>) => {
  return useQuery({
    queryKey: ['dcs', 'issues', { scanId, projectId, params }],
    queryFn: () => api.dcs.scanIssues(scanId, projectId, params),
    select: (response: { data: DcsIssuesResponse }) => response.data,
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
    select: (response: { data: unknown }) => response.data,
    enabled: !!(scanId && projectId),
  });
};

export const useIssueChips = (scanId: string, projectId: number, issueId: string) => {
  return useQuery({
    queryKey: ['dcs', 'issues', 'chips', { scanId, projectId, issueId }],
    queryFn: () => api.dcs.issueChips(scanId, projectId, issueId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!(scanId && projectId && issueId),
  });
};
