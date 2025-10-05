"use client";

import React, { Suspense } from 'react';
import ErrorBoundary from '@/components/common/ErrorBoundary';
import {
  SkeletonPage,
  SkeletonDashboard,
  SkeletonCard,
  SkeletonTable,
  SkeletonListItem,
  SkeletonForm,
  SkeletonProjectCard,
  SkeletonScanResult,
  SkeletonKeywordTracker,
  SkeletonContentEditor,
} from './skeleton-library';

// Error fallback component
const ErrorFallback = ({ error, resetErrorBoundary }: { error: Error; resetErrorBoundary: () => void }) => (
  <div className="flex flex-col items-center justify-center p-8 space-y-4">
    <div className="text-center">
      <h3 className="text-lg font-semibold text-destructive">Something went wrong</h3>
      <p className="text-sm text-muted-foreground mt-2">
        {error.message || 'An unexpected error occurred'}
      </p>
    </div>
    <button
      onClick={resetErrorBoundary}
      className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
    >
      Try again
    </button>
  </div>
);

// Loading wrapper component
interface LoadingWrapperProps {
  children: React.ReactNode;
  fallback?: React.ComponentType;
  className?: string;
}

export const LoadingWrapper = ({ children, fallback: Fallback, className }: LoadingWrapperProps) => (
  <ErrorBoundary>
    <Suspense fallback={Fallback ? <Fallback /> : <SkeletonPage className={className} />}>
      {children}
    </Suspense>
  </ErrorBoundary>
);

// Higher-order component for adding loading states
interface WithLoadingProps {
  isLoading?: boolean;
  loadingComponent?: React.ComponentType;
  error?: Error | null;
  onRetry?: () => void;
  className?: string;
}

export function withLoading<P extends object>(
  Component: React.ComponentType<P>,
  loadingComponent?: React.ComponentType
) {
  return function WithLoadingComponent({
    isLoading,
    loadingComponent: CustomLoading,
    error,
    onRetry,
    ...props
  }: P & WithLoadingProps) {
    if (error) {
      return (
        <div className="flex flex-col items-center justify-center p-8 space-y-4">
          <div className="text-center">
            <h3 className="text-lg font-semibold text-destructive">Error loading component</h3>
            <p className="text-sm text-muted-foreground mt-2">
              {error.message || 'An error occurred while loading'}
            </p>
          </div>
          {onRetry && (
            <button
              onClick={onRetry}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
            >
              Retry
            </button>
          )}
        </div>
      );
    }

    if (isLoading) {
      const LoadingComponent = CustomLoading || SkeletonCard;
      return <LoadingComponent />;
    }

    return <Component {...(props as P)} />;
  };
}

// Query loading states for React Query
export const QueryLoadingState = ({
  isLoading,
  isError,
  error,
  onRetry,
  loadingComponent,
  children
}: {
  isLoading: boolean;
  isError: boolean;
  error: Error | null;
  onRetry?: () => void;
  loadingComponent?: React.ComponentType;
  children: React.ReactNode;
}) => {
  if (isError && error) {
    return (
      <div className="flex flex-col items-center justify-center p-8 space-y-4">
        <div className="text-center">
          <h3 className="text-lg font-semibold text-destructive">Error loading data</h3>
          <p className="text-sm text-muted-foreground mt-2">
            {error.message || 'Failed to load data'}
          </p>
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
          >
            Retry
          </button>
        )}
      </div>
    );
  }

  if (isLoading) {
    const LoadingComponent = loadingComponent || SkeletonPage;
    return <LoadingComponent />;
  }

  return <>{children}</>;
};

// Skeleton loading for specific page types
export const PageLoadingStates = {
  dashboard: SkeletonDashboard,
  projectList: () => (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {Array.from({ length: 6 }).map((_, i) => (
        <SkeletonProjectCard key={i} />
      ))}
    </div>
  ),
  scanResults: () => (
    <div className="space-y-6">
      <SkeletonScanResult />
      <SkeletonTable rows={10} columns={6} />
    </div>
  ),
  keywordTracker: SkeletonKeywordTracker,
  contentEditor: SkeletonContentEditor,
  form: SkeletonForm,
  table: (rows = 5, columns = 4) => SkeletonTable({ rows, columns }),
  list: (items = 5) => (
    <div className="space-y-2">
      {Array.from({ length: items }).map((_, i) => (
        <SkeletonListItem key={i} />
      ))}
    </div>
  ),
} as const;
