import { apiClient } from './core';

export const contentBenchmarkingApi = {
  performanceHub: (projectId: number, params?: { time_period?: string; metrics?: string[] }) =>
    apiClient.get(`/api/v1/competitive/projects/${projectId}/performance-hub`, { params }),
  contentGapAnalysis: (projectId: number, params?: { competitor_domains?: string[]; keywords?: string[] }) =>
    apiClient.get(`/api/v1/competitive/projects/${projectId}/content-gap-analysis`, { params }),
  serpFeatures: (projectId: number, params?: { keywords?: string[]; location?: string }) =>
    apiClient.get(`/api/v1/competitive/projects/${projectId}/serp-features`, { params }),
  competitorContent: (projectId: number, params: { competitor_domain: string; content_type?: string; limit?: number }) =>
    apiClient.get(`/api/v1/competitive/projects/${projectId}/competitor-content`, { params }),
  competitiveInsights: (projectId: number, params?: { insight_types?: string[]; time_period?: string }) =>
    apiClient.get(`/api/v1/competitive/projects/${projectId}/competitive-insights`, { params }),
};
