import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
import type {
  MarketAnalysisRequest,
  MarketAnalysisResponse,
  MarketAnalysisSummary,
  MarketAnalysisDetail,
  MarketAnalysisProgress,
} from '@/lib/api';

// Market Explorer hooks
export const useCreateMarketAnalysis = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ projectId, data }: { projectId: number; data: MarketAnalysisRequest }) => {
      const resp = await api.marketExplorer.createAnalysis(projectId, data);
      return resp.data as MarketAnalysisResponse;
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
    refetchInterval: options?.refetchIntervalMs ?? 3000,
  });
};

export const useReanalyzeMarketAnalysis = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ explorerId }: { explorerId: string }) => {
      const resp = await api.marketExplorer.reanalyze(explorerId);
      return resp.data as MarketAnalysisResponse;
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
      return resp.data as { competitor_id: string; message: string };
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
