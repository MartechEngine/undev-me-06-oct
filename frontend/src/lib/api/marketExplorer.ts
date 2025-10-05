import { apiClient } from './core';
import type {
  MarketAnalysisRequest,
  MarketAnalysisResponse,
  MarketAnalysisSummary,
  MarketAnalysisDetail,
  MarketAnalysisProgress,
} from '@/lib/api';

export const marketExplorerApi = {
  createAnalysis: (projectId: number, data: MarketAnalysisRequest) =>
    apiClient.post<MarketAnalysisResponse>(`/api/v1/market-explorer/analyses`, data, { params: { project_id: projectId } }),
  listAnalyses: (params?: { project_id?: number; status?: import('@/lib/api').MarketAnalysisStatus; limit?: number; offset?: number }) =>
    apiClient.get<MarketAnalysisSummary[]>(`/api/v1/market-explorer/analyses`, { params }),
  getAnalysis: (explorerId: string) =>
    apiClient.get<MarketAnalysisDetail>(`/api/v1/market-explorer/analyses/${explorerId}`),
  getProgress: (explorerId: string) =>
    apiClient.get<MarketAnalysisProgress>(`/api/v1/market-explorer/analyses/${explorerId}/progress`),
  reanalyze: (explorerId: string) =>
    apiClient.post<MarketAnalysisResponse>(`/api/v1/market-explorer/analyses/${explorerId}/reanalyze`, {}),
  deleteAnalysis: (explorerId: string) =>
    apiClient.delete(`/api/v1/market-explorer/analyses/${explorerId}`),

  // Competitors
  addCompetitor: (explorerId: string, data: { competitor_name: string; website_url?: string; analysis_depth?: 'basic' | 'standard' | 'comprehensive' }) =>
    apiClient.post<{ competitor_id: string; message: string }>(`/api/v1/market-explorer/analyses/${explorerId}/competitors`, data),
  competitorMap: (explorerId: string) =>
    apiClient.get<{ title: string; competitors: Record<string, unknown>[]; chart_config: Record<string, unknown>; insights: string[] }>(`/api/v1/market-explorer/analyses/${explorerId}/competitors/map`),
  trends: (explorerId: string) =>
    apiClient.get<{ title?: string; trends?: Array<Record<string, unknown>>; chart_config?: Record<string, unknown>; insights?: string[] }>(`/api/v1/market-explorer/analyses/${explorerId}/trends`),
  opportunities: (explorerId: string) =>
    apiClient.get<{ title?: string; opportunities?: Array<Record<string, unknown>>; chart_config?: Record<string, unknown>; insights?: string[] }>(`/api/v1/market-explorer/analyses/${explorerId}/opportunities`),
};
