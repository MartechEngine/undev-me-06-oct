"use client";

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
import type {
  MarketAnalysisRequest,
  MarketAnalysisResponse,
  MarketAnalysisSummary,
  MarketAnalysisDetail,
  MarketAnalysisProgress,
} from '@/lib/api';

// Market Explorer constants
const PROGRESS_POLL_FAST = 5000; // 5 seconds when active
const PROGRESS_POLL_MEDIUM = 15000; // 15 seconds when moderately active
const PROGRESS_POLL_SLOW = 60000; // 60 seconds when inactive
const PROGRESS_POLL_INACTIVE = 300000; // 5 minutes when tab hidden

interface MarketExplorerProgressOptions {
  enabled?: boolean;
  refetchIntervalMs?: number;
  onProgressUpdate?: (progress: MarketAnalysisProgress) => void;
}

// Optimized Market Explorer Progress hook with smart polling
export const useOptimizedMarketAnalysisProgress = (
  explorerId?: string,
  options?: MarketExplorerProgressOptions
) => {
  const queryClient = useQueryClient();
  const [isActive, setIsActive] = useState(true);
  const [isVisible, setIsVisible] = useState(true);
  const [lastProgress, setLastProgress] = useState<MarketAnalysisProgress | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  // Activity detection
  useEffect(() => {
    const handleActivity = () => setIsActive(true);
    const handleInactivity = () => setIsActive(false);

    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];
    events.forEach(event => {
      document.addEventListener(event, handleActivity, true);
    });

    const inactivityTimer = setTimeout(handleInactivity, 30000); // 30 seconds of inactivity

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

  // Calculate optimal polling interval based on activity and progress status
  const getOptimalInterval = useCallback((currentProgress?: MarketAnalysisProgress) => {
    if (!isVisible) return PROGRESS_POLL_INACTIVE;
    if (!currentProgress) return PROGRESS_POLL_MEDIUM;

    const { status, progress_percentage } = currentProgress;

    // If analysis is complete, no need to poll frequently
    if (status === 'completed' || status === 'failed' || status === 'cancelled') {
      return PROGRESS_POLL_SLOW;
    }

    // If progress is high (>80%), poll more frequently for completion
    if (progress_percentage && progress_percentage > 80) {
      return PROGRESS_POLL_FAST;
    }

    // If user is active, poll moderately
    if (isActive) return PROGRESS_POLL_MEDIUM;

    // Default slow polling
    return PROGRESS_POLL_SLOW;
  }, [isActive, isVisible]);

  const progressQuery = useQuery({
    queryKey: ['marketExplorer', 'progress', 'optimized', explorerId],
    queryFn: async () => {
      const resp = await api.marketExplorer.getProgress(explorerId as string);
      return resp.data as MarketAnalysisProgress;
    },
    enabled: options?.enabled ?? !!explorerId,
    refetchInterval: (data) => getOptimalInterval(data as unknown as MarketAnalysisProgress),
    staleTime: 10000, // Consider data fresh for 10 seconds
    gcTime: 600000, // Keep in cache for 10 minutes
  });

  // Update polling interval when activity changes
  useEffect(() => {
    if (!explorerId) return;

    const newInterval = getOptimalInterval(progressQuery.data);

    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    if (isVisible) {
      intervalRef.current = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ['marketExplorer', 'progress', 'optimized', explorerId] });
      }, newInterval);
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [getOptimalInterval, isVisible, queryClient, explorerId, progressQuery.data]);

  // Call progress update callback when progress changes
  useEffect(() => {
    if (progressQuery.data && options?.onProgressUpdate && lastProgress !== progressQuery.data) {
      options.onProgressUpdate(progressQuery.data);
      setLastProgress(progressQuery.data);
    }
  }, [progressQuery.data, options, lastProgress]);

  return {
    ...progressQuery,
    isActive,
    isVisible,
    lastProgress,
  };
};
