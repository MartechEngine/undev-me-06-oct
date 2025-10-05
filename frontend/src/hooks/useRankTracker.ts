import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { ensureAllowed } from '@/lib/rateLimit';
import { RATE_LIMIT_RANK_MAX, RATE_LIMIT_RANK_WINDOW_MS } from '@/lib/constants';
import type {
  StartTrackingRequest,
  UpdateTrackingRequest,
  TrackedKeywordsResponse,
  RankingHistoryResponse,
  KeywordCompetitorsResponse,
  RankTrackerStatsResponse,
} from '@/lib/api';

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
    select: (response: { data: TrackedKeywordsResponse }) => response.data,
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
    select: (response: { data: RankingHistoryResponse }) => response.data,
    enabled: !!keywordId,
  });
};

export const useKeywordCompetitors = (keywordId: number, limit = 10) => {
  return useQuery({
    queryKey: ['rank-tracker', 'competitors', keywordId, { limit }],
    queryFn: () => api.rankTracker.competitors(keywordId, limit),
    select: (response: { data: KeywordCompetitorsResponse }) => response.data,
    enabled: !!keywordId,
  });
};

export const useRankTrackerStats = (projectId: number) => {
  return useQuery({
    queryKey: ['rank-tracker', 'stats', projectId],
    queryFn: () => api.rankTracker.stats(projectId),
    select: (response: { data: RankTrackerStatsResponse }) => response.data,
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
