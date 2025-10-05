import { apiClient } from './core';
import type {
  StartTrackingRequest,
  UpdateTrackingRequest,
  TrackedKeywordsResponse,
  RankingHistoryResponse,
  KeywordCompetitorsResponse,
  RankTrackerStatsResponse,
} from '@/lib/api';

export const rankTrackerApi = {
  startTracking: (projectId: number, data: StartTrackingRequest) =>
    apiClient.post(`/api/v1/rank-tracker/keywords`, data, { params: { project_id: projectId } }),
  update: (keywordId: number, data: UpdateTrackingRequest) =>
    apiClient.put(`/api/v1/rank-tracker/keywords/${keywordId}`, data),
  delete: (keywordId: number) =>
    apiClient.delete(`/api/v1/rank-tracker/keywords/${keywordId}`),
  list: (
    projectId: number,
    params?: { status?: string; search_engine?: string; limit?: number; offset?: number }
  ) => apiClient.get<TrackedKeywordsResponse>(`/api/v1/rank-tracker/keywords`, { params: { project_id: projectId, ...(params || {}) } }),
  history: (keywordId: number, params?: { days?: number; include_competitors?: boolean }) =>
    apiClient.get<RankingHistoryResponse>(`/api/v1/rank-tracker/keywords/${keywordId}/history`, { params }),
  check: (keywordId: number) =>
    apiClient.post(`/api/v1/rank-tracker/keywords/${keywordId}/check`, {}),
  bulkCheck: (keywordIds: number[]) =>
    apiClient.post(`/api/v1/rank-tracker/keywords/bulk-check`, { keyword_ids: keywordIds }),
  competitors: (keywordId: number, limit = 10) =>
    apiClient.get<KeywordCompetitorsResponse>(`/api/v1/rank-tracker/keywords/${keywordId}/competitors`, { params: { limit } }),
  stats: (projectId: number) =>
    apiClient.get<RankTrackerStatsResponse>(`/api/v1/rank-tracker/stats`, { params: { project_id: projectId } }),
};
