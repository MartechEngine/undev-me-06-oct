/**
 * Enterprise-grade API client with interceptors, error handling, and monitoring
 */

import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import { 
  ApiResponse, 
  ApiError, 
  ApiErrorCode, 
  ApiRequestConfig, 
  RequestInterceptor, 
  ResponseInterceptor,
  ApiTelemetryEvent,
  ResponseMetadata 
} from './types/api';

class EnterpriseApiClient {
  private client: AxiosInstance;
  private requestInterceptors: RequestInterceptor[] = [];
  private responseInterceptors: ResponseInterceptor[] = [];
  private telemetryEnabled = true;
  private correlationIdCounter = 0;

  constructor(baseURL: string, defaultTimeout = 30000) {
    this.client = axios.create({
      baseURL,
      timeout: defaultTimeout,
      headers: {
        'Content-Type': 'application/json',
        // Security-conscious defaults for requests
        'Accept': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
        // Note: Response-only headers like X-Content-Type-Options or Referrer-Policy
        // must be set by the server, not the client.
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Interceptor cleanup to avoid leaks during HMR or re-instantiation
    this.cleanupInterceptors();

    // Request interceptor
    const reqId = this.client.interceptors.request.use(
      (config: any) => {
        const correlationId = this.generateCorrelationId();
        config.headers = config.headers || {};
        config.headers['X-Correlation-ID'] = correlationId;
        config.metadata = { 
          correlationId, 
          startTime: Date.now() 
        };

        this.emitTelemetry({
          type: 'request',
          endpoint: config.url || '',
          method: config.method?.toUpperCase() || 'GET',
          correlationId,
          timestamp: new Date().toISOString(),
        });

        return config;
      },
      (error) => {
        return Promise.reject(this.normalizeError(error));
      }
    );

    // Response interceptor
    const resId = this.client.interceptors.response.use(
      (response: AxiosResponse) => {
        const duration = Date.now() - ((response.config as any).metadata?.startTime || 0);
        const correlationId = (response.config as any).metadata?.correlationId || '';

        this.emitTelemetry({
          type: 'response',
          endpoint: response.config.url || '',
          method: response.config.method?.toUpperCase() || 'GET',
          duration,
          statusCode: response.status,
          correlationId,
          timestamp: new Date().toISOString(),
        });

        return response;

      },
      (error: any) => {
        const correlationId = error.config?.metadata?.correlationId || '';
        const normalizedError = this.normalizeError(error);

        this.emitTelemetry({
          type: 'error',
          endpoint: error.config?.url || '',
          method: error.config?.method?.toUpperCase() || 'GET',
          error: normalizedError,
          correlationId,
          timestamp: new Date().toISOString(),
        });

        return Promise.reject(normalizedError);
      }
    );

    // Track interceptor IDs for later cleanup
    (this.client.defaults as any)._requestInterceptorId = reqId;
    (this.client.defaults as any)._responseInterceptorId = resId;
  }

  private generateCorrelationId(): string {
    return `req_${Date.now()}_${++this.correlationIdCounter}`;
  }

  private wrapResponse<T>(axiosResponse: AxiosResponse<T>): ApiResponse<T> {
    const metadata: ResponseMetadata = {
      timestamp: new Date().toISOString(),
      correlationId: (axiosResponse.config as any).metadata?.correlationId || '',
      requestDuration: Date.now() - ((axiosResponse.config as any).metadata?.startTime || 0),
    };

    return {
      success: true,
      data: axiosResponse.data,
      metadata,
    };
  }

  private normalizeError(error: any): ApiError {
    if (error.response) {
      // Server responded with error status
      return {
        code: this.mapStatusToErrorCode(error.response.status),
        message: error.response.data?.message || error.message || 'Request failed',
        details: error.response.data,
        timestamp: new Date().toISOString(),
        correlationId: error.config?.metadata?.correlationId,
        retryable: this.isRetryableError(error.response.status),
      };
    } else if (error.request) {
      // Network error
      return {
        code: ApiErrorCode.NETWORK_ERROR,
        message: 'Network error - please check your connection',
        timestamp: new Date().toISOString(),
        correlationId: error.config?.metadata?.correlationId,
        retryable: true,
      };
    } else {
      // Other error
      return {
        code: ApiErrorCode.UNKNOWN,
        message: error.message || 'An unexpected error occurred',
        timestamp: new Date().toISOString(),
        retryable: false,
      };
    }
  }

  private mapStatusToErrorCode(status: number): ApiErrorCode {
    switch (status) {
      case 401: return ApiErrorCode.UNAUTHORIZED;
      case 403: return ApiErrorCode.FORBIDDEN;
      case 404: return ApiErrorCode.NOT_FOUND;
      case 422: return ApiErrorCode.VALIDATION_ERROR;
      case 429: return ApiErrorCode.RATE_LIMITED;
      case 503: return ApiErrorCode.MAINTENANCE;
      default: 
        return status >= 500 ? ApiErrorCode.SERVER_ERROR : ApiErrorCode.UNKNOWN;
    }
  }

  private isRetryableError(status: number): boolean {
    return status >= 500 || status === 429 || status === 408;
  }

  private emitTelemetry(event: ApiTelemetryEvent) {
    if (!this.telemetryEnabled) return;
    
    // In production, send to monitoring service
    if (process.env.NODE_ENV === 'development') {
      console.debug('[API Telemetry]', event);
    }
    
    // TODO: Send to monitoring service (DataDog, New Relic, etc.)
  }

  // Ensure we don't accumulate interceptors (important for HMR and tests)
  private cleanupInterceptors() {
    const anyDefaults = this.client.defaults as any;
    const reqId = anyDefaults._requestInterceptorId;
    const resId = anyDefaults._responseInterceptorId;
    if (typeof reqId === 'number') {
      this.client.interceptors.request.eject(reqId);
      anyDefaults._requestInterceptorId = undefined;
    }
    if (typeof resId === 'number') {
      this.client.interceptors.response.eject(resId);
      anyDefaults._responseInterceptorId = undefined;
    }
  }

  // Public API methods
  async get<T>(url: string, config?: ApiRequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.get<T>(url, config as AxiosRequestConfig);
    return this.wrapResponse(response);
  }

  async post<T>(url: string, data?: unknown, config?: ApiRequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.post<T>(url, data, config as AxiosRequestConfig);
    return this.wrapResponse(response);
  }

  async put<T>(url: string, data?: unknown, config?: ApiRequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.put<T>(url, data, config as AxiosRequestConfig);
    return this.wrapResponse(response);
  }

  async patch<T>(url: string, data?: unknown, config?: ApiRequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.patch<T>(url, data, config as AxiosRequestConfig);
    return this.wrapResponse(response);
  }

  async delete<T>(url: string, config?: ApiRequestConfig): Promise<ApiResponse<T>> {
    const response = await this.client.delete<T>(url, config as AxiosRequestConfig);
    return this.wrapResponse(response);
  }

  // Interceptor management
  addRequestInterceptor(interceptor: RequestInterceptor) {
    this.requestInterceptors.push(interceptor);
    const id = this.client.interceptors.request.use(
      (config) => (interceptor.onRequest ? (interceptor.onRequest(config as any) as any) : config),
      (error) => (interceptor.onRequestError ? interceptor.onRequestError(error) : Promise.reject(error))
    );
    (this.client.defaults as any)._extraRequestInterceptorIds = (
      (this.client.defaults as any)._extraRequestInterceptorIds || []
    ).concat(id);
  }

  addResponseInterceptor(interceptor: ResponseInterceptor) {
    this.responseInterceptors.push(interceptor);
    const id = this.client.interceptors.response.use(
      (response) => (interceptor.onResponse ? (interceptor.onResponse(response as any) as any) : response),
      (error) => (interceptor.onResponseError ? interceptor.onResponseError(error) : Promise.reject(error))
    );
    (this.client.defaults as any)._extraResponseInterceptorIds = (
      (this.client.defaults as any)._extraResponseInterceptorIds || []
    ).concat(id);
  }

  // Auth token management
  setAuthToken(token: string) {
    this.client.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  }

  clearAuthToken() {
    delete this.client.defaults.headers.common['Authorization'];
  }

  // Telemetry control
  enableTelemetry() {
    this.telemetryEnabled = true;
  }

  disableTelemetry() {
    this.telemetryEnabled = false;
  }
}

// Create singleton instance
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
export const enterpriseApiClient = new EnterpriseApiClient(API_BASE_URL);

// Auth token management from localStorage
if (typeof window !== 'undefined') {
  const token = localStorage.getItem('auth_token');
  if (token) {
    enterpriseApiClient.setAuthToken(token);
  }
}

export default enterpriseApiClient;
