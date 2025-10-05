import { AxiosError } from 'axios';

// Error types for better error handling
export interface APIError {
  message: string;
  status?: number;
  code?: string;
  details?: unknown;
}

// Type guards for optional properties
function isCodeLike(value: unknown): value is { code?: string } {
  return typeof value === 'object' && value !== null && 'code' in value;
}

function isExtraLike(value: unknown): value is { extra?: unknown } {
  return typeof value === 'object' && value !== null && 'extra' in value;
}

// Standardized error handler for API calls
export function handleAPIError(error: unknown): APIError {
  // Handle Axios errors
  if (error instanceof AxiosError) {
    const status = error.response?.status;
    const message = error.response?.data?.message || error.message || 'An unexpected error occurred';

    return {
      message,
      status,
      code: error.code,
      details: error.response?.data,
    };
  }

  // Handle standard errors
  if (error instanceof Error) {
    const code = isCodeLike(error) ? error.code : undefined;
    const details = isExtraLike(error) ? error.extra : undefined;
    return {
      message: error.message,
      code,
      details,
    };
  }

  // Handle unknown errors
  return {
    message: typeof error === 'string' ? error : 'An unexpected error occurred',
  };
}

// Error boundary helper for React Query hooks
export function withErrorHandling<T extends any[], R>(
  fn: (...args: T) => Promise<R>,
  options: {
    fallback?: R;
    logError?: boolean;
    onError?: (error: APIError) => void;
  } = {}
) {
  return async (...args: T): Promise<R> => {
    try {
      return await fn(...args);
    } catch (error) {
      const apiError = handleAPIError(error);

      if (options.logError !== false) {
        console.error('API Error:', apiError);
      }

      options.onError?.(apiError);

      // If no fallback provided, re-throw the error
      if (typeof options.fallback === 'undefined') {
        throw error;
      }

      return options.fallback;
    }
  };
}

// Retry configuration helper
export function shouldRetryError(error: unknown): boolean {
  const apiError = handleAPIError(error);

  // Don't retry client errors (4xx)
  if (apiError.status && apiError.status >= 400 && apiError.status < 500) {
    return false;
  }

  // Don't retry specific error codes
  if (apiError.code === 'ECONNABORTED' || apiError.code === 'ENOTFOUND') {
    return false;
  }

  return true;
}

// Error message sanitizer for production
export function sanitizeErrorMessage(error: APIError, isProduction: boolean): string {
  if (!isProduction) {
    return error.message;
  }

  // In production, don't expose internal error details
  switch (error.status) {
    case 400:
      return 'Invalid request. Please check your input and try again.';
    case 401:
      return 'Authentication required. Please log in again.';
    case 403:
      return 'Access denied. You do not have permission to perform this action.';
    case 404:
      return 'The requested resource was not found.';
    case 500:
      return 'A server error occurred. Please try again later.';
    default:
      return 'An unexpected error occurred. Please try again.';
  }
}

// Query retry configuration
export const queryRetryConfig = {
  retry: (failureCount: number, error: unknown) => {
    if (!shouldRetryError(error)) {
      return false;
    }
    return failureCount < 3;
  },
  retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
};

// Mutation retry configuration
export const mutationRetryConfig = {
  retry: (failureCount: number, error: unknown) => {
    if (!shouldRetryError(error)) {
      return false;
    }
    return failureCount < 1;
  },
};
