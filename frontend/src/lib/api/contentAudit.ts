import { apiClient } from './core';

export const contentAuditApi = {
  createAudit: (projectId: number, data: { target_url?: string; seed_paths?: string[]; max_pages?: number; include_sitemap?: boolean }) =>
    apiClient.post(`/api/v1/content-audit/projects/${projectId}/content-audits`, data),
  listAudits: (projectId: number) =>
    apiClient.get(`/api/v1/content-audit/projects/${projectId}/content-audits`),
  getAudit: (auditId: number) =>
    apiClient.get(`/api/v1/content-audit/content-audits/${auditId}`),
  getResults: (auditId: number, params?: { limit?: number; offset?: number }) =>
    apiClient.get(`/api/v1/content-audit/content-audits/${auditId}/results`, { params }),
  getInsights: (auditId: number) =>
    apiClient.get(`/api/v1/content-audit/content-audits/${auditId}/insights`),
  deleteAudit: (auditId: number) =>
    apiClient.delete(`/api/v1/content-audit/content-audits/${auditId}`),
  cancelAudit: (auditId: number) =>
    apiClient.post(`/api/v1/content-audit/content-audits/${auditId}/cancel`, {}),
};
