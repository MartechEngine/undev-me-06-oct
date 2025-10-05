import { apiClient } from './core';
import type { ContentRepurposingJobCreate, ContentRepurposingJobResponse, CreditEstimateRequest, CreditEstimateResponse } from '@/lib/api';

export const contentRepurposeApi = {
  createJob: (projectId: number, data: ContentRepurposingJobCreate) =>
    apiClient.post<ContentRepurposingJobResponse>(`/api/v1/content-repurpose/projects/${projectId}/repurpose-jobs`, data),
  listJobs: (projectId: number, params?: { limit?: number; offset?: number }) =>
    apiClient.get<ContentRepurposingJobResponse[]>(`/api/v1/content-repurpose/projects/${projectId}/repurpose-jobs`, { params }),
  getJob: (jobId: number) =>
    apiClient.get<ContentRepurposingJobResponse>(`/api/v1/content-repurpose/repurpose-jobs/${jobId}`),
  estimateCredits: (data: CreditEstimateRequest) =>
    apiClient.post<CreditEstimateResponse>('/api/v1/content-repurpose/estimate-credits', data),
};
