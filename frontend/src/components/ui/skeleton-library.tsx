"use client";

import React from 'react';
import { Skeleton } from '@/components/ui/skeleton';
import { Card, CardContent, CardHeader } from '@/components/ui/card';

interface AccessibleSkeletonProps {
  className?: string;
  ariaLabel?: string;
  announce?: boolean;
}

const statusProps = (ariaLabel?: string, announce = true) => ({
  role: 'status' as const,
  'aria-busy': true,
  ...(ariaLabel ? { 'aria-label': ariaLabel } : {}),
  ...(announce ? { 'aria-live': 'polite' as const } : {}),
});

// Base skeleton component with consistent styling
interface SkeletonBaseProps {
  className?: string;
  style?: React.CSSProperties;
}

const SkeletonBase = ({ className, style }: SkeletonBaseProps) => (
  <Skeleton className={`bg-muted/50 ${className || ''}`} style={style} aria-hidden="true" />
);

// Text skeleton variants
interface SkeletonTextProps extends AccessibleSkeletonProps {
  lines?: number;
}

export const SkeletonText = ({
  lines = 1,
  className,
  ariaLabel = 'Loading content',
  announce = true,
}: SkeletonTextProps) => (
  <div className={`space-y-2 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    {Array.from({ length: lines }).map((_, i) => (
      <SkeletonBase key={i} className="h-4 w-full" style={{ width: i === lines - 1 ? '60%' : '100%' }} />
    ))}
  </div>
);

// Avatar skeleton
export const SkeletonAvatar = ({
  size = 'md',
  className,
  ariaLabel = 'Loading avatar',
  announce = false,
}: { size?: 'sm' | 'md' | 'lg'; className?: string } & AccessibleSkeletonProps) => {
  const sizeClasses = {
    sm: 'h-8 w-8',
    md: 'h-12 w-12',
    lg: 'h-16 w-16'
  };

  return (
    <span className="inline-flex" {...statusProps(ariaLabel, announce)}>
      <SkeletonBase className={`${sizeClasses[size]} rounded-full ${className || ''}`} />
    </span>
  );
};

// Button skeleton
export const SkeletonButton = ({
  variant = 'default',
  className,
  ariaLabel = 'Loading button',
  announce = false,
}: { variant?: 'default' | 'sm' | 'lg' | 'icon'; className?: string } & AccessibleSkeletonProps) => {
  const variantClasses = {
    default: 'h-10 w-24',
    sm: 'h-8 w-20',
    lg: 'h-12 w-32',
    icon: 'h-10 w-10 rounded-md'
  };

  return (
    <span className="inline-flex" {...statusProps(ariaLabel, announce)}>
      <SkeletonBase className={`${variantClasses[variant]} ${className || ''}`} />
    </span>
  );
};

// Card skeleton
export const SkeletonCard = ({
  className,
  ariaLabel = 'Loading card',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div {...statusProps(ariaLabel, announce)}>
    <Card className={className}>
      <CardHeader>
        <SkeletonText lines={1} announce={false} />
        <SkeletonText lines={2} announce={false} />
      </CardHeader>
      <CardContent>
        <SkeletonText lines={3} announce={false} />
      </CardContent>
    </Card>
  </div>
);

// List item skeleton
export const SkeletonListItem = ({
  className,
  ariaLabel = 'Loading list item',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div className={`flex items-center space-x-4 p-4 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    <SkeletonAvatar size="sm" announce={false} />
    <div className="flex-1 space-y-2">
      <SkeletonBase className="h-4 w-3/4" />
      <SkeletonBase className="h-3 w-1/2" />
    </div>
    <SkeletonButton variant="sm" announce={false} />
  </div>
);

// Table skeleton
export const SkeletonTable = ({
  rows = 5,
  columns = 4,
  className,
  ariaLabel = 'Loading table',
  announce = true,
}: { rows?: number; columns?: number; className?: string } & AccessibleSkeletonProps) => (
  <div className={`space-y-3 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    {/* Table header */}
    <div className="flex space-x-4">
      {Array.from({ length: columns }).map((_, i) => (
        <SkeletonBase key={i} className="h-6 flex-1" />
      ))}
    </div>

    {/* Table rows */}
    {Array.from({ length: rows }).map((_, rowIndex) => (
      <div key={rowIndex} className="flex space-x-4">
        {Array.from({ length: columns }).map((_, colIndex) => (
          <SkeletonBase key={colIndex} className="h-4 flex-1" />
        ))}
      </div>
    ))}
  </div>
);

// Dashboard skeleton with multiple cards
export const SkeletonDashboard = ({
  className,
  ariaLabel = 'Loading dashboard',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div className={`space-y-6 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    {/* Stats cards row */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <Card key={i}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <SkeletonBase className="h-4 w-20" />
            <SkeletonBase className="h-4 w-4" />
          </CardHeader>
          <CardContent>
            <SkeletonBase className="h-8 w-16 mb-2" />
            <SkeletonBase className="h-3 w-24" />
          </CardContent>
        </Card>
      ))}
    </div>

    {/* Chart area */}
    <Card>
      <CardHeader>
        <SkeletonBase className="h-6 w-32" />
        <SkeletonBase className="h-4 w-48" />
      </CardHeader>
      <CardContent>
        <SkeletonBase className="h-64 w-full" />
      </CardContent>
    </Card>

    {/* Table */}
    <Card>
      <CardHeader>
        <SkeletonBase className="h-6 w-24" />
        <SkeletonBase className="h-4 w-40" />
      </CardHeader>
      <CardContent>
        <SkeletonTable rows={5} columns={3} />
      </CardContent>
    </Card>
  </div>
);

// Form skeleton
export const SkeletonForm = ({
  fields = 4,
  className,
  ariaLabel = 'Loading form',
  announce = true,
}: { fields?: number; className?: string } & AccessibleSkeletonProps) => (
  <div className={`space-y-6 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    <div className="space-y-2">
      <SkeletonBase className="h-4 w-16" />
      <SkeletonBase className="h-10 w-full" />
    </div>

    {Array.from({ length: fields - 1 }).map((_, i) => (
      <div key={i} className="space-y-2">
        <SkeletonBase className="h-4 w-20" />
        <SkeletonBase className="h-10 w-full" />
      </div>
    ))}

    <div className="flex space-x-4">
      <SkeletonButton variant="default" />
      <SkeletonButton variant="default" />
    </div>
  </div>
);

// Navigation skeleton
export const SkeletonNavigation = ({
  items = 6,
  className,
  ariaLabel = 'Loading navigation',
  announce = true,
}: { items?: number; className?: string } & AccessibleSkeletonProps) => (
  <div className={`space-y-2 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    {Array.from({ length: items }).map((_, i) => (
      <div key={i} className="flex items-center space-x-3 p-2">
        <SkeletonBase className="h-4 w-4" />
        <SkeletonBase className="h-4 flex-1" />
      </div>
    ))}
  </div>
);

// Page skeleton with header and content
export const SkeletonPage = ({
  className,
  ariaLabel = 'Loading page',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div className={`space-y-6 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    {/* Page header */}
    <div className="space-y-2">
      <SkeletonBase className="h-8 w-48" />
      <SkeletonBase className="h-4 w-64" />
    </div>

    {/* Page content */}
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 space-y-6">
        <SkeletonCard />
        <SkeletonTable rows={6} columns={4} />
      </div>
      <div className="space-y-6">
        <SkeletonCard />
        <SkeletonCard />
      </div>
    </div>
  </div>
);

// Specific component skeletons for common use cases
export const SkeletonProjectCard = ({
  className,
  ariaLabel = 'Loading project card',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div {...statusProps(ariaLabel, announce)}>
    <Card className={className}>
      <CardHeader>
        <div className="flex items-center space-x-4">
          <SkeletonAvatar size="sm" announce={false} ariaLabel="Loading project avatar" />
          <div className="space-y-2 flex-1">
            <SkeletonBase className="h-5 w-32" />
            <SkeletonBase className="h-4 w-24" />
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <SkeletonText lines={2} announce={false} />
      </CardContent>
    </Card>
  </div>
);

export const SkeletonScanResult = ({
  className,
  ariaLabel = 'Loading scan result',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div {...statusProps(ariaLabel, announce)}>
    <Card className={className}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SkeletonBase className="h-6 w-40" />
            <SkeletonBase className="h-4 w-32" />
          </div>
          <SkeletonButton variant="sm" announce={false} ariaLabel="Loading action" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="text-center space-y-2">
              <SkeletonBase className="h-8 w-12 mx-auto" />
              <SkeletonBase className="h-4 w-16 mx-auto" />
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  </div>
);

export const SkeletonKeywordTracker = ({
  className,
  ariaLabel = 'Loading keyword tracker',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div {...statusProps(ariaLabel, announce)}>
    <Card className={className}>
      <CardHeader>
        <SkeletonBase className="h-6 w-32" />
        <SkeletonBase className="h-4 w-48" />
      </CardHeader>
      <CardContent>
        <SkeletonTable rows={8} columns={5} announce={false} />
      </CardContent>
    </Card>
  </div>
);

export const SkeletonContentEditor = ({
  className,
  ariaLabel = 'Loading content editor',
  announce = true,
}: AccessibleSkeletonProps) => (
  <div className={`space-y-6 ${className || ''}`} {...statusProps(ariaLabel, announce)}>
    <div className="flex items-center justify-between">
      <SkeletonBase className="h-8 w-40" />
      <div className="flex space-x-2">
        <SkeletonButton variant="sm" ariaLabel="Loading toolbar" />
        <SkeletonButton variant="sm" ariaLabel="Loading toolbar" />
      </div>
    </div>
    <SkeletonBase className="h-96 w-full" />
    <div className="flex justify-end space-x-2">
      <SkeletonButton variant="default" ariaLabel="Loading action" />
      <SkeletonButton variant="default" ariaLabel="Loading action" />
    </div>
  </div>
);
