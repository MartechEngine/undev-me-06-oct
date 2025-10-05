"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';

// Constants for activity-based polling optimization
export const POLLING_INTERVALS = {
  FAST: 5000, // 5 seconds for active users
  MEDIUM: 15000, // 15 seconds for moderately active users
  SLOW: 60000, // 60 seconds for inactive users
  VERY_SLOW: 300000, // 5 minutes for hidden tabs
} as const;

export interface ActivityState {
  isActive: boolean;
  isVisible: boolean;
  lastActivity: number;
}

// Hook for detecting user activity and page visibility
export const useActivityDetection = () => {
  const [activityState, setActivityState] = useState<ActivityState>({
    isActive: true,
    isVisible: true,
    lastActivity: Date.now(),
  });

  const activityTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    const handleActivity = () => {
      setActivityState(prev => ({
        ...prev,
        isActive: true,
        lastActivity: Date.now(),
      }));

      // Reset inactivity timer
      if (activityTimeoutRef.current) {
        clearTimeout(activityTimeoutRef.current);
        activityTimeoutRef.current = null;
      }

      // Set user as inactive after 30 seconds of no activity
      activityTimeoutRef.current = setTimeout(() => {
        setActivityState(prev => ({ ...prev, isActive: false }));
      }, 30000);
    };

    const handleVisibilityChange = () => {
      setActivityState(prev => ({
        ...prev,
        isVisible: !document.hidden,
      }));
    };

    // Activity events to listen for
    const activityEvents = [
      'mousedown',
      'keydown',
      'scroll',
      'touchstart',
      'click',
      'mousemove',
      'keypress'
    ];

    activityEvents.forEach(event => {
      document.addEventListener(event, handleActivity, { passive: true });
    });

    document.addEventListener('visibilitychange', handleVisibilityChange);

    return () => {
      activityEvents.forEach(event => {
        document.removeEventListener(event, handleActivity);
      });
      document.removeEventListener('visibilitychange', handleVisibilityChange);
      if (activityTimeoutRef.current) {
        clearTimeout(activityTimeoutRef.current);
      }
    };
  }, []);

  return activityState;
};

// Hook for optimizing query refetch intervals based on activity
export const useSmartPolling = (
  baseInterval: number = POLLING_INTERVALS.MEDIUM,
  options?: {
    pauseWhenHidden?: boolean;
    slowWhenInactive?: boolean;
    fastWhenActive?: boolean;
  }
) => {
  const activityState = useActivityDetection();

  const getOptimizedInterval = useCallback(() => {
    const { isActive, isVisible } = activityState;

    // If tab is hidden, use very slow polling or pause
    if (!isVisible) {
      return options?.pauseWhenHidden ? false : POLLING_INTERVALS.VERY_SLOW;
    }

    // If user is active, use fast polling
    if (options?.fastWhenActive && isActive) {
      return POLLING_INTERVALS.FAST;
    }

    // If user is inactive, use slow polling
    if (options?.slowWhenInactive && !isActive) {
      return POLLING_INTERVALS.SLOW;
    }

    // Default to base interval
    return baseInterval;
  }, [activityState, baseInterval, options]);

  return {
    ...activityState,
    getOptimizedInterval,
    shouldPoll: activityState.isVisible, // Don't poll when tab is hidden
  };
};

// Hook for batching multiple API calls to reduce network requests
export const useQueryBatcher = () => {
  const queryClient = useQueryClient();
  const pendingQueries = useRef<Map<string, Promise<any>>>(new Map());

  const batchQuery = useCallback(async (queryKey: string[], queryFn: () => Promise<any>) => {
    const key = JSON.stringify(queryKey);

    // If query is already pending, return the existing promise
    if (pendingQueries.current.has(key)) {
      return pendingQueries.current.get(key);
    }

    // Create new query promise
    const queryPromise = queryFn().finally(() => {
      pendingQueries.current.delete(key);
    });

    pendingQueries.current.set(key, queryPromise);
    return queryPromise;
  }, []);

  const invalidateBatch = useCallback((queryKeys: string[][]) => {
    queryKeys.forEach(key => {
      queryClient.invalidateQueries({ queryKey: key });
    });
  }, [queryClient]);

  return {
    batchQuery,
    invalidateBatch,
    pendingQueries: pendingQueries.current,
  };
};

// Hook for managing real-time subscriptions with connection pooling
export const useSubscriptionManager = () => {
  const [activeSubscriptions, setActiveSubscriptions] = useState<Set<string>>(new Set());

  const subscribe = useCallback((subscriptionId: string, callback: () => void) => {
    setActiveSubscriptions(prev => new Set([...prev, subscriptionId]));

    return () => {
      setActiveSubscriptions(prev => {
        const newSet = new Set(prev);
        newSet.delete(subscriptionId);
        return newSet;
      });
    };
  }, []);

  const unsubscribe = useCallback((subscriptionId: string) => {
    setActiveSubscriptions(prev => {
      const newSet = new Set(prev);
      newSet.delete(subscriptionId);
      return newSet;
    });
  }, []);

  const isSubscribed = useCallback((subscriptionId: string) => {
    return activeSubscriptions.has(subscriptionId);
  }, [activeSubscriptions]);

  return {
    activeSubscriptions: Array.from(activeSubscriptions),
    subscribe,
    unsubscribe,
    isSubscribed,
    subscriptionCount: activeSubscriptions.size,
  };
};
