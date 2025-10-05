import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Content Benchmarking endpoints (Competitive Features)
export const usePerformanceHub = (projectId: number, params?: { time_period?: string; metrics?: string[] }) => {
  return useQuery({
    queryKey: ['competitive', 'performance-hub', projectId, params],
    queryFn: () => api.contentBenchmarking.performanceHub(projectId, params),
    enabled: !!projectId,
  });
};

export const useContentGapAnalysis = (projectId: number, params?: { competitor_domains?: string[]; keywords?: string[] }) => {
  return useQuery({
    queryKey: ['competitive', 'content-gap-analysis', projectId, params],
    queryFn: () => api.contentBenchmarking.contentGapAnalysis(projectId, params),
    enabled: !!projectId,
  });
};

export const useSerpFeatures = (projectId: number, params?: { keywords?: string[]; location?: string }) => {
  return useQuery({
    queryKey: ['competitive', 'serp-features', projectId, params],
    queryFn: () => api.contentBenchmarking.serpFeatures(projectId, params),
    enabled: !!projectId,
  });
};

export const useCompetitorContent = (projectId: number, params: { competitor_domain: string; content_type?: string; limit?: number }) => {
  return useQuery({
    queryKey: ['competitive', 'competitor-content', projectId, params],
    queryFn: () => api.contentBenchmarking.competitorContent(projectId, params),
    enabled: !!projectId && !!params.competitor_domain,
  });
};

export const useCompetitiveInsights = (projectId: number, params?: { insight_types?: string[]; time_period?: string }) => {
  return useQuery({
    queryKey: ['competitive', 'competitive-insights', projectId, params],
    queryFn: () => api.contentBenchmarking.competitiveInsights(projectId, params),
    enabled: !!projectId,
  });
};
