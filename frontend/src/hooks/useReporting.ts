import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { ReportingSummary } from '@/lib/api';

export const useReportingSummary = () => {
  return useQuery({
    queryKey: ['reporting', 'summary'],
    queryFn: () => api.reporting.summary(),
    select: (response: { data: ReportingSummary }) => response.data,
  });
};
