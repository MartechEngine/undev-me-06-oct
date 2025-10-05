import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// GSC hooks
export const useGscTopKeywords = (projectId: number, days = 28, limit = 10) => {
  return useQuery({
    queryKey: ['gsc', 'top-keywords', projectId, { days, limit }],
    queryFn: () => api.gsc.topKeywords(projectId, days, limit),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};
