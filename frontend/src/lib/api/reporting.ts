import { apiClient } from './core';
import type { TemplateResponse, ReportingOut, ReportsListResponse, ReportDetail } from '@/lib/api';

export interface TemplateCreateRequest {
  name: string;
  content_type: string;
  category?: string;
  template_data: Record<string, unknown>;
  is_public?: boolean;
}

export interface TemplateUpdateRequest {
  name?: string;
  content_type?: string;
  category?: string;
  template_data?: Record<string, unknown>;
  is_public?: boolean;
}

export interface TemplatesListResponse {
  templates: TemplateResponse[];
  total: number;
  limit: number;
  offset: number;
}

export const reportingApi = {
  summary: () =>
    apiClient
      .get<ReportingOut>('/api/v1/reporting/')
      .then((response) => ({ ...response, data: response.data.summary })),
  list: (params?: { project_id?: number; limit?: number; offset?: number }) =>
    apiClient.get<ReportsListResponse>('/api/v1/reporting/reports', { params }),
  detail: (reportId: string) => apiClient.get<ReportDetail>(`/api/v1/reporting/reports/${reportId}`),

  // Template management endpoints
  listTemplates: (params?: { content_type?: string; category?: string; public_only?: boolean; limit?: number; offset?: number }) =>
    apiClient.get<TemplatesListResponse>('/api/v1/reporting/templates', { params }),
  getTemplate: (templateId: string) => apiClient.get<TemplateResponse>(`/api/v1/reporting/templates/${templateId}`),
  createTemplate: (data: TemplateCreateRequest) => apiClient.post<TemplateResponse>('/api/v1/reporting/templates', data),
  updateTemplate: (templateId: string, data: TemplateUpdateRequest) => apiClient.put<TemplateResponse>(`/api/v1/reporting/templates/${templateId}`, data),
  deleteTemplate: (templateId: string) => apiClient.delete(`/api/v1/reporting/templates/${templateId}`),
};
