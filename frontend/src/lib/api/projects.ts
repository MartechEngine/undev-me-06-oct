import { apiClient } from './core';

export interface Project {
  id: string | number;
  name: string;
  url?: string;
  domain?: string;
  primary_domain?: string;
}

export type ProjectDomainType = 'primary' | 'competitor';

export interface ProjectDomain {
  id: number;
  project_id: number;
  domain: string;
  type: ProjectDomainType;
  position: number;
  is_primary: boolean;
  validation_state: string;
  integrations: Record<string, unknown>;
  created_at: string;
  updated_at?: string | null;
}

export interface ProjectDomainSuggestion {
  domain: string;
  confidence: number;
}

export const projectsApi = {
  list: (include_archived = false) =>
    apiClient.get<Project[]>('/api/v1/projects/', { params: { include_archived } }),
  create: (arg: string | { name: string; primary_domain?: string }) =>
    apiClient.post<Project>(
      '/api/v1/projects/',
      typeof arg === 'string' ? { name: arg } : arg
    ),
  get: (projectId: number) => apiClient.get<Project>(`/api/v1/projects/${projectId}`),
  update: (projectId: number, name: string) => apiClient.patch<Project>(`/api/v1/projects/${projectId}`, { name }),
  archive: (projectId: number) => apiClient.post<{ success: boolean }>(`/api/v1/projects/${projectId}/archive`),
  validateDomain: (
    projectId: number,
    data: { primary_domain?: string; method?: 'auto' | 'dns' | 'http' | 'ssl' | 'content' }
  ) => apiClient.post(`/api/v1/projects/${projectId}/validate-domain`, data),
  getSettings: (projectId: number) =>
    apiClient.get<{ project_id: number; settings: Record<string, unknown> }>(`/api/v1/projects/${projectId}/settings`),
  updateSettings: (projectId: number, settings: Record<string, unknown>) =>
    apiClient.patch<{ project_id: number; settings: Record<string, unknown> }>(`/api/v1/projects/${projectId}/settings`, { settings }),
  getDomainValidationLatest: (projectId: number) =>
    apiClient.get<{ project_id?: number; primary_domain?: string; method?: string; status: string; checked_at?: string; details?: Record<string, unknown> }>(
      `/api/v1/projects/${projectId}/domain-validation/latest`
    ),
  listDomains: (projectId: number) =>
    apiClient.get<ProjectDomain[]>(`/api/v1/projects/${projectId}/domains`),
  addDomain: (
    projectId: number,
    payload: { domain: string; type: ProjectDomainType; position?: number; integrations?: Record<string, unknown> }
  ) => apiClient.post<ProjectDomain>(`/api/v1/projects/${projectId}/domains`, payload),
  updateDomain: (
    projectId: number,
    domainId: number,
    payload: { promote_to_primary?: boolean; position?: number; integrations?: Record<string, unknown> }
  ) => apiClient.patch<ProjectDomain>(`/api/v1/projects/${projectId}/domains/${domainId}`, payload),
  deleteDomain: (projectId: number, domainId: number) =>
    apiClient.delete<{ success: boolean }>(`/api/v1/projects/${projectId}/domains/${domainId}`),
  suggestDomains: (projectId: number, params?: { limit?: number }) =>
    apiClient.get<ProjectDomainSuggestion[]>(`/api/v1/projects/${projectId}/domains/suggestions`, { params }),
  // Placeholder endpoints for Import/Export features
  importProjects: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiClient.post<{ imported: number; failed: number; errors?: Array<{ row: number; message: string }> }>(
      '/api/v1/projects/import',
      form,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
  },
  exportProjects: (params?: { include_archived?: boolean }) =>
    apiClient.get<Blob>(
      '/api/v1/projects/export',
      { params, responseType: 'blob' }
    ),
};
