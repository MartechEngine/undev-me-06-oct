import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Typed selector helper that works for AxiosResponse<T> and { data: T }
const selectData = <T>(response: { data: T }) => response.data;

// Only remaining hooks in useApi.ts after modularization
export const useCancelScan = () => {
  return useQuery({
    queryKey: ['scans', 'cancel'],
    queryFn: () => api.scans.cancel(0, ''), // Placeholder - should be moved to useScans
    enabled: false, // Disabled by default
  });
};

export const useACSOverview = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'overview', projectId],
    queryFn: () => api.dcs.acsOverview(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useACSRecommendations = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'recommendations', projectId],
    queryFn: () => api.dcs.acsRecommendations(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useCoreWebVitals = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'performance', 'core-web-vitals', projectId],
    queryFn: () => api.dcs.coreWebVitals(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};
