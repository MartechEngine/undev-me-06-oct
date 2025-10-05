import axios, { AxiosError, AxiosResponse } from 'axios';
import { handleAPIError, sanitizeErrorMessage } from '@/lib/errorHandling';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

apiClient.interceptors.request.use(
  (config) => {
    const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
    if (token) {
      (config.headers as any).Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('auth_user');
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }

    if (error.response?.data) {
      const errorData: unknown = error.response.data;
      if (typeof errorData === 'object' && errorData !== null && 'error' in errorData) {
        const err = (errorData as { error: { code?: string; message?: string; extra?: unknown } }).error;
        const apiErr = handleAPIError(error);
        const message = sanitizeErrorMessage(apiErr, process.env.NODE_ENV === 'production');
        const transformedError = new Error(err?.message || message || 'An error occurred');
        (transformedError as { code?: string | undefined; extra?: unknown; status?: number }).code = err?.code ?? apiErr.code;
        (transformedError as { code?: string | undefined; extra?: unknown; status?: number }).extra = err?.extra ?? apiErr.details;
        (transformedError as { code?: string | undefined; extra?: unknown; status?: number }).status = error.response.status ?? apiErr.status;
        return Promise.reject(transformedError);
      }

      if (typeof errorData === 'object' && errorData !== null && 'detail' in errorData) {
        const detail = (errorData as { detail: unknown }).detail;
        let message = 'Validation error';
        let code: string | undefined = undefined;
        if (Array.isArray(detail)) {
          const msgs = detail
            .map((d) => (typeof d === 'object' && d !== null && 'msg' in d ? String((d as { msg: unknown }).msg) : ''))
            .filter(Boolean)
            .join(', ');
          message = msgs || message;
        } else if (typeof detail === 'string') {
          message = detail;
        } else if (typeof detail === 'object' && detail !== null) {
          const d = detail as { code?: string; message?: string; error?: string };
          message = d.message || d.error || message;
          code = d.code;
        }
        const apiErr = handleAPIError(error);
        const sanitized = sanitizeErrorMessage({ ...apiErr, message }, process.env.NODE_ENV === 'production');
        const transformedError = new Error(sanitized);
        (transformedError as { status?: number; code?: string }).status = error.response.status ?? apiErr.status;
        if (code) (transformedError as { status?: number; code?: string }).code = code;
        return Promise.reject(transformedError);
      }
    }

    const apiErr = handleAPIError(error);
    const message = sanitizeErrorMessage(apiErr, process.env.NODE_ENV === 'production');
    const transformedError = new Error(message);
    (transformedError as { status?: number; code?: string }).status = apiErr.status;
    (transformedError as { status?: number; code?: string }).code = apiErr.code;
    return Promise.reject(transformedError);
  }
);
