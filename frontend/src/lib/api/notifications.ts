import { apiClient } from './core';

export interface NotificationItem {
  id: number;
  type: string;
  title: string;
  content: string;
  link_url?: string | null;
  priority: string;
  metadata?: Record<string, unknown> | null;
  user_id: number;
  project_id?: number | null;
  is_read: boolean;
  created_at: string;
  expires_at?: string | null;
  is_expired: boolean;
}

export interface NotificationListResponse {
  notifications: NotificationItem[];
  total_count?: number | null;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface UnreadCount { unread_count: number }

export const notificationsApi = {
  list: (params?: { project_id?: number; unread_only?: boolean; limit?: number; offset?: number }) =>
    apiClient.get<NotificationListResponse>('/api/v1/notifications/', { params }),
  unreadCount: (project_id?: number) =>
    apiClient.get<UnreadCount>('/api/v1/notifications/unread-count', { params: { project_id } }),
  markRead: (notification_ids: number[]) =>
    apiClient.post<{ success: boolean; marked_count: number; message: string }>(
      '/api/v1/notifications/mark-read',
      { notification_ids }
    ),
  markAllRead: (project_id?: number) =>
    apiClient.post<{ success: boolean; marked_count: number; message: string }>(
      '/api/v1/notifications/mark-all-read',
      undefined,
      { params: { project_id } }
    ),
  get: (id: number) => apiClient.get<NotificationItem>(`/api/v1/notifications/${id}`),
  delete: (id: number) => apiClient.delete<{ success: boolean }>(`/api/v1/notifications/${id}`),
};
