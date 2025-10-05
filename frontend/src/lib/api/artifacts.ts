import { apiClient } from './core';
import type { EvidenceManifest } from '@/lib/api';

export const artifactsApi = {
  getScanManifest: (projectId: number, scanId: string, params?: { page_id?: number; ttl_seconds?: number }) =>
    apiClient.get<EvidenceManifest>(`/api/v1/projects/${projectId}/scans/${scanId}/manifest`, { params }),
  getAssetSignedUrl: (projectId: number, assetId: number, ttl_seconds = 300) =>
    apiClient.get<{ asset_id: number; project_id: number; signed_url: string; expires_at: string }>(`/api/v1/projects/${projectId}/assets/${assetId}/signed-url`, { params: { ttl_seconds } }),
};
