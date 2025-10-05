"use client";

import { useState, useCallback, useEffect } from 'react';

// Loading state management hook
export interface LoadingState {
  isLoading: boolean;
  error: Error | null;
  data: any | null;
}

/**
 * useLoadingState Hook - Accessible Loading State Management
 *
 * This hook provides comprehensive loading state management with built-in accessibility support.
 * It returns structured props that can be spread onto components for automatic ARIA attribute propagation.
 *
 * @example
 * ```tsx
 * import { useLoadingState } from '@/hooks/useLoadingState';
 * import { useAccessibility } from '@/hooks/useAccessibility';
 *
 * function MyComponent() {
 *   const { announce } = useAccessibility();
 *   const loadingState = useLoadingState();
 *
 *   const handleAsyncOperation = async () => {
 *     loadingState.startLoading();
 *     announce('Loading data', 'polite');
 *
 *     try {
 *       const data = await fetchData();
 *       loadingState.stopLoading(data);
 *       announce('Data loaded successfully', 'polite');
 *     } catch (error) {
 *       loadingState.setError(error);
 *       announce('Failed to load data', 'assertive');
 *     }
 *   };
 *
 *   // Spread accessibility props onto container
 *   return (
 *     <div {...loadingState.accessibilityProps}>
 *       {loadingState.isLoading ? (
 *         <div>Loading...</div>
 *       ) : loadingState.hasError ? (
 *         <div>Error: {loadingState.error.message}</div>
 *       ) : (
 *         <div>Data: {loadingState.data}</div>
 *       )}
 *     </div>
 *   );
 * }
 * ```
 *
 * @param initialData - Initial data value
 * @returns LoadingState interface with accessibility helpers
 */

export const useLoadingState = <T = any>(initialData?: T) => {
  const [state, setState] = useState<LoadingState>({
    isLoading: false,
    error: null,
    data: initialData || null,
  });

  const startLoading = useCallback(() => {
    setState(prev => ({
      ...prev,
      isLoading: true,
      error: null,
    }));
  }, []);

  const stopLoading = useCallback((data?: T) => {
    setState(prev => ({
      ...prev,
      isLoading: false,
      data: data !== undefined ? data : prev.data,
    }));
  }, []);

  const setError = useCallback((error: Error) => {
    setState(prev => ({
      ...prev,
      isLoading: false,
      error,
    }));
  }, []);

  const setData = useCallback((data: T) => {
    setState(prev => ({
      ...prev,
      data,
      error: null,
    }));
  }, []);

  const reset = useCallback(() => {
    setState({
      isLoading: false,
      error: null,
      data: initialData || null,
    });
  }, [initialData]);

  const retry = useCallback(() => {
    setState(prev => ({
      ...prev,
      error: null,
    }));
  }, []);

  return {
    ...state,
    startLoading,
    stopLoading,
    setError,
    setData,
    reset,
    retry,
    hasData: state.data !== null,
    hasError: state.error !== null,
    // Accessibility props that can be spread onto containers
    accessibilityProps: {
      'aria-busy': state.isLoading,
      'aria-live': state.isLoading ? 'polite' : 'off',
      role: state.isLoading ? 'status' : undefined,
      'aria-label': state.isLoading ? 'Loading content' : undefined,
    } as const,
  };
};

// Hook for delayed loading states (useful for preventing flash of loading state)
export const useDelayedLoading = (delay = 300) => {
  const [showLoading, setShowLoading] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setShowLoading(true);
    }, delay);

    return () => clearTimeout(timer);
  }, [delay]);

  return showLoading;
};

/**
 * useProgressiveLoading Hook - Accessible Progressive Loading States
 *
 * Manages multi-step loading processes with accessibility announcements.
 * Automatically announces current step and completion status.
 *
 * @example
 * ```tsx
 * import { useProgressiveLoading } from '@/hooks/useLoadingState';
 * import { useAccessibility } from '@/hooks/useAccessibility';
 *
 * function MultiStepLoader() {
 *   const { announce } = useAccessibility();
 *   const steps = ['Initializing', 'Loading data', 'Processing', 'Complete'];
 *   const { currentStep, markStepComplete, getCurrentStepLabel, progress } = useProgressiveLoading(steps);
 *
 *   useEffect(() => {
 *     announce(`Step ${currentStep + 1}: ${getCurrentStepLabel()}`, 'polite');
 *   }, [currentStep, getCurrentStepLabel, announce]);
 *
 *   return (
 *     <div role="status" aria-live="polite" aria-label={`Loading progress: ${Math.round(progress)}% complete`}>
 *       <div>Current: {getCurrentStepLabel()}</div>
 *       <progress value={progress} max={100} />
 *     </div>
 *   );
 * }
 * ```
 */;

// Hook for progressive loading states
export interface ProgressiveLoadingState {
  initial: boolean;
  intermediate: boolean;
  complete: boolean;
}

export const useProgressiveLoading = (steps: string[]) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [completedSteps, setCompletedSteps] = useState<Set<number>>(new Set());

  const markStepComplete = useCallback((stepIndex: number) => {
    setCompletedSteps(prev => new Set([...prev, stepIndex]));
    if (stepIndex === currentStep) {
      setCurrentStep(prev => Math.min(prev + 1, steps.length - 1));
    }
  }, [currentStep, steps.length]);

  const resetProgress = useCallback(() => {
    setCurrentStep(0);
    setCompletedSteps(new Set());
  }, []);

  const getProgressState = useCallback((): ProgressiveLoadingState => {
    const initial = currentStep === 0 && completedSteps.size === 0;
    const intermediate = currentStep > 0 && currentStep < steps.length - 1;
    const complete = currentStep === steps.length - 1;

    return {
      initial,
      intermediate,
      complete,
    };
  }, [currentStep, completedSteps, steps.length]);

  const getCurrentStepLabel = useCallback(() => {
    return steps[currentStep] || '';
  }, [steps, currentStep]);

  return {
    currentStep,
    completedSteps: Array.from(completedSteps),
    markStepComplete,
    resetProgress,
    getProgressState,
    getCurrentStepLabel,
    isComplete: completedSteps.size === steps.length,
    progress: (completedSteps.size / steps.length) * 100,
  };
};

// Hook for managing multiple loading states
export const useMultiLoading = () => {
  const [loadingStates, setLoadingStates] = useState<Record<string, boolean>>({});
  const [errors, setErrors] = useState<Record<string, Error | null>>({});

  const startLoading = useCallback((key: string) => {
    setLoadingStates(prev => ({ ...prev, [key]: true }));
    setErrors(prev => ({ ...prev, [key]: null }));
  }, []);

  const stopLoading = useCallback((key: string) => {
    setLoadingStates(prev => ({ ...prev, [key]: false }));
  }, []);

  const setError = useCallback((key: string, error: Error) => {
    setErrors(prev => ({ ...prev, [key]: error }));
    setLoadingStates(prev => ({ ...prev, [key]: false }));
  }, []);

  const clearError = useCallback((key: string) => {
    setErrors(prev => ({ ...prev, [key]: null }));
  }, []);

  const isLoading = useCallback((key: string) => {
    return loadingStates[key] || false;
  }, [loadingStates]);

  const hasError = useCallback((key: string) => {
    return errors[key] !== null;
  }, [errors]);

  const getError = useCallback((key: string) => {
    return errors[key];
  }, [errors]);

  const isAnyLoading = useCallback(() => {
    return Object.values(loadingStates).some(Boolean);
  }, [loadingStates]);

  const hasAnyError = useCallback(() => {
    return Object.values(errors).some(Boolean);
  }, [errors]);

  return {
    loadingStates,
    errors,
    startLoading,
    stopLoading,
    setError,
    clearError,
    isLoading,
    hasError,
    getError,
    isAnyLoading,
    hasAnyError,
  };
};

// Hook for managing async operations with loading states
export const useAsyncOperation = <T = any>(
  asyncFn: (...args: any[]) => Promise<T>,
  options?: {
    onSuccess?: (data: T) => void;
    onError?: (error: Error) => void;
    showToast?: boolean;
  }
) => {
  const [isPending, setIsPending] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [data, setData] = useState<T | null>(null);

  const execute = useCallback(async (...args: any[]) => {
    setIsPending(true);
    setError(null);

    try {
      const result = await asyncFn(...args);
      setData(result);
      options?.onSuccess?.(result);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error occurred');
      setError(error);
      options?.onError?.(error);
      throw error;
    } finally {
      setIsPending(false);
    }
  }, [asyncFn, options]);

  return {
    execute,
    isPending,
    error,
    data,
    reset: () => {
      setIsPending(false);
      setError(null);
      setData(null);
    },
  };
};

// Utility functions for loading state management
export const LoadingUtils = {
  // Simulate loading delay for testing
  delay: (ms: number) => new Promise(resolve => setTimeout(resolve, ms)),

  // Create a loading state with timeout
  withTimeout: <T>(promise: Promise<T>, timeoutMs: number, timeoutError?: Error): Promise<T> => {
    const timeoutPromise = new Promise<never>((_, reject) => {
      setTimeout(() => reject(timeoutError || new Error('Operation timed out')), timeoutMs);
    });

    return Promise.race([promise, timeoutPromise]);
  },

  // Retry function with exponential backoff
  retry: async <T>(
    fn: () => Promise<T>,
    maxAttempts = 3,
    baseDelay = 1000
  ): Promise<T> => {
    let lastError: Error;

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        return await fn();
      } catch (error) {
        lastError = error instanceof Error ? error : new Error('Unknown error');

        if (attempt === maxAttempts) {
          throw lastError;
        }

        const delay = baseDelay * Math.pow(2, attempt - 1);
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }

    throw lastError!;
  },
};
