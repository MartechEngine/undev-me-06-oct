import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';

// Content Planner hooks
export const useListPlanItems = (params?: { project_id?: number; status?: string; content_type?: string; start_date?: string; end_date?: string; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['contentPlanner', 'planItems', params],
    queryFn: async () => {
      const resp = await api.contentPlanner.listPlanItems(params);
      return resp.data as Array<{ id: string; title: string; content_type: string; status: string; scheduled_date?: string; due_date?: string; created_at: string }>; // minimal typing
    },
  });
};

export const useCreatePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: { title: string; content_type: string; project_id?: number; description?: string; scheduled_date?: string; due_date?: string; target_audience?: string; keywords?: string[]; channels?: string[]; priority?: string; estimated_hours?: number; assigned_to?: number }) => {
      const resp = await api.contentPlanner.createPlanItem(data);
      return resp.data;
    },
    onSuccess: (_res, variables) => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
      if (variables.project_id) {
        queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems', { project_id: variables.project_id }] });
      }
    },
  });
};

export const useUpdatePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ itemId, data }: { itemId: string; data: Partial<{ title: string; description: string; status: string; scheduled_date: string; due_date: string; published_date: string; target_audience: string; keywords: string[]; channels: string[]; priority: string; estimated_hours: number; actual_hours: number; assigned_to: number; writer_session_id: string; social_campaign_id: string }> }) => {
      const resp = await api.contentPlanner.updatePlanItem(itemId, data);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
    },
  });
};

export const useDeletePlanItem = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (itemId: string) => {
      await api.contentPlanner.deletePlanItem(itemId);
      return itemId;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contentPlanner', 'planItems'] });
    },
  });
};

export const useCalendarView = (params?: { project_id?: number; start_date?: string; end_date?: string }) => {
  return useQuery({
    queryKey: ['contentPlanner', 'calendar', params],
    queryFn: async () => {
      const resp = await api.contentPlanner.getCalendarView(params);
      return resp.data;
    },
  });
};
