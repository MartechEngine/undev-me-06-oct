import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isValidURL } from '@/lib/validation';
import { ensureAllowed } from '@/lib/rateLimit';
import { RECENT_SCANS_STALE_TIME_MS, RATE_LIMIT_SCAN_MAX, RATE_LIMIT_SCAN_WINDOW_MS } from '@/lib/constants';

export const useCreateScan = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, scanType, target }: { projectId: number; scanType: string; target: string }) =>
      withErrorHandling(async () => {
        ensureAllowed('scan:create', RATE_LIMIT_SCAN_MAX, RATE_LIMIT_SCAN_WINDOW_MS);
        const safeTarget = sanitizeText(target, 2048);
        if (!isValidURL(safeTarget)) {
          throw new Error('Please provide a valid URL to scan');
        }
        const safeType = sanitizeText(scanType, 64);
        return api.scans.create(projectId, safeType, safeTarget);
      })(),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['scans', 'recent', variables.projectId] });
    },
  });
};

export const useRecentScans = (projectId: number) => {
  return useQuery({
    queryKey: ['scans', 'recent', projectId],
    queryFn: async () => {
      const response = await api.scans.recent(projectId);
      return response.data;
    },
    enabled: !!projectId,
    staleTime: RECENT_SCANS_STALE_TIME_MS,
    refetchOnWindowFocus: false,
  });
};
