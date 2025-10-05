import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
import type {
  ContentRepurposingJobCreate,
  ContentRepurposingJobResponse,
  CreditEstimateRequest,
  CreditEstimateResponse,
} from '@/lib/api';

// Content Repurpose hooks
export const useContentRepurposeJobs = (projectId: number, params?: { limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentRepurpose', 'jobs', projectId, params],
    queryFn: () => api.contentRepurpose.listJobs(projectId, params),
    select: (response: { data: ContentRepurposingJobResponse[] }) => response.data,
    enabled: !!projectId,
  });
};

export const useContentRepurposeJob = (jobId: number) => {
  return useQuery({
    queryKey: ['contentRepurpose', 'job', jobId],
    queryFn: () => api.contentRepurpose.getJob(jobId),
    select: (response: { data: ContentRepurposingJobResponse }) => response.data,
    enabled: !!jobId,
  });
};

export const useCreateContentRepurposeJob = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: ContentRepurposingJobCreate }) =>
      api.contentRepurpose.createJob(projectId, data),
    onSuccess: (response, { projectId }) => {
      // Invalidate jobs list for the project
      queryClient.invalidateQueries({ queryKey: ['contentRepurpose', 'jobs', projectId] });
      // Add the new job to cache
      queryClient.setQueryData(['contentRepurpose', 'job', response.data.id], response);
    },
  });
};

export const useEstimateRepurposeCredits = () => {
  return useMutation({
    mutationFn: (data: CreditEstimateRequest) => api.contentRepurpose.estimateCredits(data),
  });
};
