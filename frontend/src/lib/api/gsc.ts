import { apiClient } from './core';

export interface GscTopKeywordItem {
  query: string;
  total_clicks: number;
  total_impressions: number;
  avg_ctr: number;
  avg_position: number;
}

export interface GscTopKeywordsResponse { keywords: GscTopKeywordItem[] }

export const gscApi = {
  topKeywords: (projectId: number, days = 28, limit = 10) =>
    apiClient.get<GscTopKeywordsResponse>(`/api/v1/projects/${projectId}/gsc/top-keywords`, { params: { days, limit } }),
};
