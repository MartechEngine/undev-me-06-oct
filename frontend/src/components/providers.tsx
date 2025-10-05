'use client';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from 'next-themes';
import { useEffect, useRef, useState } from 'react';
import { EvidenceDrawerProvider } from '@/components/evidence/EvidenceDrawer';
import ErrorBoundary from '@/components/common/ErrorBoundary';
import { AccessibilityProvider } from '@/components/ui/accessibility-components';
import { SessionTimeoutProvider } from '@/hooks/useSessionTimeout';

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 5 * 60 * 1000, // 5 minutes
        retry: (failureCount, error: unknown) => {
          // Don't retry on 401/403 errors (authentication/authorization)
          if (error && typeof error === 'object' && 'status' in error) {
            const status = (error as { status: number }).status;
            if (status === 401 || status === 403) {
              return false;
            }
          }
          return failureCount < 3;
        },
        retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
      },
      mutations: {
        retry: (failureCount, error: unknown) => {
          // Don't retry mutations on client errors
          if (error && typeof error === 'object' && 'status' in error) {
            const status = (error as { status: number }).status;
            if (status >= 400 && status < 500) {
              return false;
            }
          }
          return failureCount < 1;
        },
      },
    },
  }));

  const handleError = (error: Error, errorInfo: React.ErrorInfo) => {
    // Global error handling - could integrate with error reporting service
    console.error('Global error caught:', error, errorInfo);

    // Log to external service in production
    if (typeof window !== 'undefined' && process.env.NODE_ENV === 'production') {
      console.error('Production error:', {
        message: error.message,
        stack: error.stack,
        componentStack: errorInfo.componentStack,
        timestamp: new Date().toISOString(),
      });
    }
  };

  // Session inactivity timeout and auto-logout
  const inactivityTimerRef = useRef<number | null>(null);
  const timeoutMinutes = Number(process.env.NEXT_PUBLIC_SESSION_TIMEOUT_MINUTES || 30);
  const timeoutMs = Math.max(5, timeoutMinutes) * 60 * 1000; // minimum 5 minutes

  const clearAuthAndRedirect = () => {
    try {
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
    } catch {}
    if (typeof window !== 'undefined') {
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
  };

  const handleSessionExtend = () => {
    // Session extension is handled by SessionTimeoutProvider
    console.log('Session extended by user');
  };

  const handleSessionTimeout = () => {
    // Clear auth and redirect to login
    clearAuthAndRedirect();
  };

  return (
    <ErrorBoundary
      onError={handleError}
      showDetails={process.env.NODE_ENV === 'development'}
    >
      <QueryClientProvider client={queryClient}>
        <ThemeProvider
          attribute="class"
          defaultTheme="dark"
          enableSystem={false}
          disableTransitionOnChange
        >
          <AccessibilityProvider>
            <SessionTimeoutProvider
              timeoutMinutes={timeoutMinutes}
              warningMinutes={5}
              onTimeout={handleSessionTimeout}
              onExtend={handleSessionExtend}
            >
              <EvidenceDrawerProvider>
                {children}
              </EvidenceDrawerProvider>
            </SessionTimeoutProvider>
          </AccessibilityProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
