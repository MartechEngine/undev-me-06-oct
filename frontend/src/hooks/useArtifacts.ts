import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Artifacts / Evidence endpoints
export const useScanManifest = (projectId: number, scanId: string, params?: { page_id?: number; ttl_seconds?: number }) => {
  return useQuery({
    queryKey: ['artifacts', 'scan-manifest', projectId, scanId, params],
    queryFn: () => api.artifacts.getScanManifest(projectId, scanId, params),
    enabled: !!projectId && !!scanId,
  });
};

export const useAssetSignedUrl = (projectId: number, assetId: number, ttl_seconds = 300) => {
  return useQuery({
    queryKey: ['artifacts', 'asset-signed-url', projectId, assetId, ttl_seconds],
    queryFn: () => api.artifacts.getAssetSignedUrl(projectId, assetId, ttl_seconds),
    enabled: !!projectId && !!assetId,
  });
};
