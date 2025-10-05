import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';

// Bulk action hooks
export const useBulkActionPreview = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId, actionId, issueIds }: { projectId: number; scanId: string; actionId: string; issueIds: string[] }) =>
      api.dcs.bulkActionPreview(projectId, scanId, actionId, issueIds),
  });
};

export const useExecuteBulkAction = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId, actionId, issueIds, action_params }: { projectId: number; scanId: string; actionId: string; issueIds: string[]; action_params?: Record<string, unknown> }) =>
      api.dcs.executeBulkAction(projectId, scanId, actionId, { issue_ids: issueIds, action_params }),
  });
};

// Evidence hooks
export const useIssueDetail = () => {
  return useMutation({
    mutationFn: async ({ projectId, issueId }: { projectId: number; issueId: string }): Promise<unknown> => {
      const resp = await api.dcs.issueDetail(projectId, issueId);
      return resp.data; // Already mapped by the API layer
    },
  });
};

export const useIssueEvidence = () => {
  return useMutation({
    mutationFn: ({ projectId, issueId, types }: { projectId: number; issueId: string; types?: string[] }) =>
      api.dcs.issueEvidence(projectId, issueId, types),
  });
};
