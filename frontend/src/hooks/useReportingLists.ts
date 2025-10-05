import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Reporting lists
export const useUserReportsList = (page = 1, page_size = 20) => {
  return useQuery({
    queryKey: ['reporting', 'list', 'user', { page, page_size }],
    queryFn: async () => {
      const resp = await api.reporting.list({ limit: page_size, offset: (page - 1) * page_size });
      const data = resp.data; // ReportsListResponse
      return {
        items: (data.reports || []).map((r) => ({
          id: Number(r.id),
          name: r.title,
          status: r.status,
          updated_at: r.updated_at,
        })),
        total: data.total,
        page,
        page_size,
      };
    },
  });
};

export const useReportingListProject = (projectId: number, page = 1, page_size = 20) => {
  return useQuery({
    queryKey: ['reporting', 'project', projectId, page, page_size],
    queryFn: async () => {
      const resp = await api.reporting.list({ project_id: projectId, limit: page_size, offset: (page - 1) * page_size });
      const data = resp.data; // ReportsListResponse
      return {
        items: (data.reports || []).map((r) => ({
          id: Number(r.id),
          name: r.title,
          status: r.status,
          updated_at: r.updated_at,
        })),
        total: data.total,
        page,
        page_size,
      };
    },
    enabled: !!projectId,
  });
};

export const useReportDetail = (reportId: string) => {
  return useQuery({
    queryKey: ['reporting', 'detail', reportId],
    queryFn: () => api.reporting.detail(reportId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!reportId,
  });
};
