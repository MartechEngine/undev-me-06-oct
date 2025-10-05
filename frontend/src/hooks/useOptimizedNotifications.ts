"use client";

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';

// Notification constants
const NOTIFICATIONS_POLL_MS = 60000; // 60 seconds
const FAST_POLL_MS = 30000; // 30 seconds for active sessions
const SLOW_POLL_MS = 300000; // 5 minutes for inactive sessions

interface NotificationData {
  unreadCount: number;
  notifications: Array<{
    id: number;
    title: string;
    content: string;
    is_read: boolean;
    created_at: string;
    link_url?: string;
  }>;
}

// Optimized notification hook with smart polling
export const useOptimizedNotifications = (projectId?: number) => {
  const queryClient = useQueryClient();
  const [isActive, setIsActive] = useState(true);
  const [isVisible, setIsVisible] = useState(true);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const router = useRouter();

  // Activity detection
  useEffect(() => {
    const handleActivity = () => setIsActive(true);
    const handleInactivity = () => setIsActive(false);

    // Listen for user activity
    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];
    events.forEach(event => {
      document.addEventListener(event, handleActivity, true);
    });

    // Inactivity timer
    const inactivityTimer = setTimeout(handleInactivity, 60000); // 1 minute of inactivity

    return () => {
      events.forEach(event => {
        document.removeEventListener(event, handleActivity, true);
      });
      clearTimeout(inactivityTimer);
    };
  }, []);

  // Page visibility detection
  useEffect(() => {
    const handleVisibilityChange = () => {
      setIsVisible(!document.hidden);
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => document.removeEventListener('visibilitychange', handleVisibilityChange);
  }, []);

  // Calculate optimal polling interval
  const getOptimalInterval = useCallback(() => {
    if (!isVisible) return SLOW_POLL_MS; // Slow polling when tab is hidden
    if (isActive) return FAST_POLL_MS; // Fast polling when user is active
    return NOTIFICATIONS_POLL_MS; // Normal polling when inactive
  }, [isActive, isVisible]);

  // Combined notifications query with optimized polling
  const notificationsQuery = useQuery({
    queryKey: ['notifications', 'combined', projectId],
    queryFn: async (): Promise<NotificationData> => {
      const [unreadResponse, listResponse] = await Promise.all([
        api.notifications.unreadCount(projectId),
        api.notifications.list({ project_id: projectId, limit: 10, offset: 0 })
      ]);

      return {
        unreadCount: (unreadResponse.data as { unread_count: number })?.unread_count ?? 0,
        notifications: (listResponse.data as { notifications: any[] })?.notifications ?? []
      };
    },
    refetchInterval: getOptimalInterval,
    enabled: true,
    staleTime: 15000, // Consider data fresh for 15 seconds
    gcTime: 300000, // Keep in cache for 5 minutes
  });

  // Update polling interval when activity changes
  useEffect(() => {
    const newInterval = getOptimalInterval();

    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    if (isVisible) {
      intervalRef.current = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ['notifications', 'combined'] });
      }, newInterval);
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [getOptimalInterval, isVisible, queryClient]);

  // Mark all notifications as read
  const markAllReadMutation = useMutation({
    mutationFn: ({ project_id }: { project_id?: number }) => api.notifications.markAllRead(project_id),
    onSuccess: (_res, vars) => {
      // Update the query data optimistically
      queryClient.setQueryData(['notifications', 'combined', vars?.project_id], (oldData: NotificationData | undefined) => {
        if (!oldData) return oldData;
        return {
          ...oldData,
          unreadCount: 0,
          notifications: oldData.notifications.map(n => ({ ...n, is_read: true }))
        };
      });
    }
  });

  // Mark specific notifications as read
  const markReadMutation = useMutation({
    mutationFn: (notification_ids: number[]) => api.notifications.markRead(notification_ids),
    onSuccess: () => {
      // Invalidate to refresh the data
      queryClient.invalidateQueries({ queryKey: ['notifications', 'combined'] });
    }
  });

  return {
    ...notificationsQuery,
    markAllRead: markAllReadMutation.mutateAsync,
    markRead: markReadMutation.mutateAsync,
    isActive,
    isVisible,
  };
};
