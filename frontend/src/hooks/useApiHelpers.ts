import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Typed selector helper that works for AxiosResponse<T> and { data: T }
export const selectData = <T>(response: { data: T }) => response.data;
