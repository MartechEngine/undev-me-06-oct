'use client';

import React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import ErrorBoundary from '@/components/common/ErrorBoundary';
import { Toaster } from '@/components/ui/toaster';

// Global error boundary provider for the entire application
async function Devtools() {
  if (process.env.NODE_ENV !== 'development') return null;
  try {
    // @ts-expect-error: optional dev dependency, not required in production builds
    const mod = await import('@tanstack/react-query-devtools');
    const ReactQueryDevtools = mod.ReactQueryDevtools;
    return <ReactQueryDevtools initialIsOpen={false} />;
  } catch {
    return null;
  }
}

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [queryClient] = React.useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // Retry failed requests 2 times with exponential backoff
            retry: (failureCount, error: unknown) => {
              const status = typeof error === 'object' && error !== null && 'status' in error
                ? Number((error as { status?: number }).status)
                : undefined;
              if (status && status >= 400 && status < 500) {
                return false;
              }
              return failureCount < 2;
            },
            retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
            // Cache successful responses for 5 minutes
            staleTime: 5 * 60 * 1000,
            // Background refetch stale data
            refetchOnWindowFocus: false,
            refetchOnMount: true,
          },
          mutations: {
            // Retry mutations once on network errors
            retry: (failureCount, error: unknown) => {
              const status = typeof error === 'object' && error !== null && 'status' in error
                ? Number((error as { status?: number }).status)
                : undefined;
              if (status && status >= 400 && status < 500) {
                return false;
              }
              return failureCount < 1;
            },
          },
        },
      })
  );

  const handleError = React.useCallback((error: Error, errorInfo: React.ErrorInfo) => {
    // Global error handling - could integrate with error reporting service
    console.error('Global error boundary caught error:', error, errorInfo);
  }, []);

  return (
    <ErrorBoundary
      onError={handleError}
      showDetails={process.env.NODE_ENV === 'development'}
    >
      <QueryClientProvider client={queryClient}>
        {children}
        <Toaster />
        {process.env.NODE_ENV === 'development' ? <Devtools /> : null}
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

// API-specific error boundary for data fetching operations
export function APIErrorBoundary({
  children,
  fallback
}: {
  children: React.ReactNode;
  fallback?: React.ReactNode;
}) {
  return (
    <ErrorBoundary
      fallback={fallback || (
        <div className="flex flex-col items-center justify-center p-8 text-center">
          <div className="text-muted-foreground mb-4">
            Failed to load data. Please try again.
          </div>
          <button
            onClick={() => window.location.reload()}
            className="text-sm text-primary hover:underline"
          >
            Refresh page
          </button>
        </div>
      )}
      onError={(error, errorInfo) => {
        console.error('API Error Boundary:', error, errorInfo);
      }}
    >
      {children}
    </ErrorBoundary>
  );
}
