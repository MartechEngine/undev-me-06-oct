import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';

// Content Audit hooks
export const useCreateAudit = () => {
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: { target_url?: string; seed_paths?: string[]; max_pages?: number; include_sitemap?: boolean } }) =>
      api.contentAudit.createAudit(projectId, data),
  });
};

export const useListAudits = (projectId: number) => {
  return useQuery({
    queryKey: ['contentAudit', 'audits', projectId],
    queryFn: () => api.contentAudit.listAudits(projectId),
    enabled: !!projectId,
  });
};

export const useGetAudit = (auditId: number) => {
  return useQuery({
    queryKey: ['contentAudit', 'audit', auditId],
    queryFn: () => api.contentAudit.getAudit(auditId),
    enabled: !!auditId,
  });
};

export const useGetResults = (auditId: number, params?: { limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentAudit', 'results', auditId, params],
    queryFn: () => api.contentAudit.getResults(auditId, params),
    enabled: !!auditId,
  });
};

export const useGetInsights = (auditId: number) => {
  return useQuery({
    queryKey: ['contentAudit', 'insights', auditId],
    queryFn: () => api.contentAudit.getInsights(auditId),
    enabled: !!auditId,
  });
};

export const useDeleteAudit = () => {
  return useMutation({
    mutationFn: (auditId: number) => api.contentAudit.deleteAudit(auditId),
  });
};

export const useCancelAudit = () => {
  return useMutation({
    mutationFn: (auditId: number) => api.contentAudit.cancelAudit(auditId),
  });
};
