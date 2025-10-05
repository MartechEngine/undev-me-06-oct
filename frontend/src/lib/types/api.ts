/**
 * Enterprise-grade API response types and contracts
 * Provides unified response handling, error management, and type safety
 */

// Base API response envelope with metadata
export interface ApiResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: ApiError;
  metadata?: ResponseMetadata;
}

// Standardized error format
export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  timestamp: string;
  correlationId?: string;
  retryable?: boolean;
}

// Response metadata for pagination, timing, etc.
export interface ResponseMetadata {
  timestamp: string;
  correlationId: string;
  requestDuration?: number;
  pagination?: PaginationMetadata;
  cacheInfo?: CacheMetadata;
}

export interface PaginationMetadata {
  page: number;
  pageSize: number;
  totalCount: number;
  totalPages: number;
  hasNext: boolean;
  hasPrevious: boolean;
}

export interface CacheMetadata {
  cached: boolean;
  cacheKey?: string;
  ttl?: number;
  source: 'cache' | 'api' | 'fallback';
}

// Request configuration
export interface ApiRequestConfig {
  timeout?: number;
  retries?: number;
  retryDelay?: number;
  correlationId?: string;
  skipCache?: boolean;
  optimistic?: boolean;
}

// Error types for different scenarios
export enum ApiErrorCode {
  NETWORK_ERROR = 'NETWORK_ERROR',
  TIMEOUT = 'TIMEOUT',
  UNAUTHORIZED = 'UNAUTHORIZED',
  FORBIDDEN = 'FORBIDDEN',
  NOT_FOUND = 'NOT_FOUND',
  VALIDATION_ERROR = 'VALIDATION_ERROR',
  SERVER_ERROR = 'SERVER_ERROR',
  RATE_LIMITED = 'RATE_LIMITED',
  MAINTENANCE = 'MAINTENANCE',
  UNKNOWN = 'UNKNOWN'
}

// Loading states for hooks
export interface ApiState<T> {
  data?: T;
  error?: ApiError;
  isLoading: boolean;
  isError: boolean;
  isSuccess: boolean;
  lastUpdated?: string;
}

// Hook configuration
export interface UseApiOptions<T> {
  enabled?: boolean;
  refetchOnWindowFocus?: boolean;
  refetchOnReconnect?: boolean;
  staleTime?: number;
  cacheTime?: number;
  retry?: boolean | number;
  retryDelay?: number;
  onSuccess?: (data: T) => void;
  onError?: (error: ApiError) => void;
  select?: (data: T) => unknown;
  optimisticUpdate?: Partial<T>;
}

// Client interceptor types
export interface RequestInterceptor {
  onRequest?: (config: ApiRequestConfig) => ApiRequestConfig | Promise<ApiRequestConfig>;
  onRequestError?: (error: unknown) => Promise<never>;
}

export interface ResponseInterceptor {
  onResponse?: <T>(response: ApiResponse<T>) => ApiResponse<T> | Promise<ApiResponse<T>>;
  onResponseError?: (error: ApiError) => Promise<never>;
}

// Monitoring and telemetry
export interface ApiMetrics {
  requestCount: number;
  errorCount: number;
  averageResponseTime: number;
  cacheHitRate: number;
  retryCount: number;
}

export interface ApiTelemetryEvent {
  type: 'request' | 'response' | 'error' | 'retry' | 'cache_hit' | 'cache_miss';
  endpoint: string;
  method: string;
  duration?: number;
  statusCode?: number;
  error?: ApiError;
  correlationId: string;
  timestamp: string;
}
