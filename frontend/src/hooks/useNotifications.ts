import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';

// Notifications hooks
export const useNotificationsList = (params?: { project_id?: number; unread_only?: boolean; limit?: number; offset?: number }, options?: { refetchIntervalMs?: number; enabled?: boolean }) => {
  return useQuery({
    queryKey: ['notifications', 'list', params],
    queryFn: () => api.notifications.list(params),
    select: (response: { data: unknown }) => response.data,
    refetchInterval: options?.refetchIntervalMs ?? 60000,
    enabled: options?.enabled ?? true,
  });
};

export const useUnreadNotificationsCount = (project_id?: number, options?: { refetchIntervalMs?: number; enabled?: boolean }) => {
  return useQuery({
    queryKey: ['notifications', 'unread-count', project_id],
    queryFn: () => api.notifications.unreadCount(project_id),
    select: (response: { data: unknown }) => response.data,
    refetchInterval: options?.refetchIntervalMs ?? 60000,
    enabled: options?.enabled ?? true,
  });
};

export const useMarkAllNotificationsRead = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ project_id }: { project_id?: number }) => api.notifications.markAllRead(project_id),
    onSuccess: (_res, vars) => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count', vars?.project_id] });
    }
  });
};

export const useMarkNotificationsRead = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (notification_ids: number[]) => api.notifications.markRead(notification_ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] });
    }
  });
};
