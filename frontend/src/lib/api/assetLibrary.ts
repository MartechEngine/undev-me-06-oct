import { apiClient } from './core';
import type { AssetResponse, FolderResponse, CollectionResponse, SignedUrlResponse } from '@/lib/api';

export const assetLibraryApi = {
  upload: (form: FormData) =>
    apiClient.post<AssetResponse>(
      '/api/v1/asset-library/upload',
      form,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    ),
  listAssets: (params?: {
    project_id?: number;
    folder_id?: string;
    asset_type?: string;
    status?: string;
    search?: string;
    tags?: string; // comma-separated
    favorites_only?: boolean;
    limit?: number;
    offset?: number;
  }) => apiClient.get<AssetResponse[]>('/api/v1/asset-library/assets', { params }),
  getAsset: (assetId: string) =>
    apiClient.get<AssetResponse>(`/api/v1/asset-library/assets/${assetId}`),
  updateAsset: (assetId: string, data: Partial<Pick<AssetResponse, 'title' | 'description' | 'alt_text' | 'tags'>> & { folder_id?: string; is_favorite?: boolean }) =>
    apiClient.put<AssetResponse>(`/api/v1/asset-library/assets/${assetId}`, data),
  deleteAsset: (assetId: string) =>
    apiClient.delete(`/api/v1/asset-library/assets/${assetId}`),
  downloadAsset: (assetId: string) =>
    apiClient.get(`/api/v1/asset-library/assets/${assetId}/download`, { responseType: 'blob' }),
  getSignedUrl: (assetId: string, ttl_seconds = 300) =>
    apiClient.get<SignedUrlResponse>(`/api/v1/asset-library/assets/${assetId}/signed-url`, { params: { ttl_seconds } }),
  headAsset: (assetId: string) =>
    apiClient.head(`/api/v1/asset-library/assets/${assetId}/head`),

  // Signed upload (GCS only)
  createSignedUploadUrl: (data: { original_filename: string; content_type: string; project_id?: number; folder_id?: string }) =>
    apiClient.post<{ upload_url: string; expires_at: string; storage_uri: string; key: string }>(`/api/v1/asset-library/upload-url`, data),
  finalizeExternalUpload: (data: { original_filename: string; storage_uri: string; file_size: number; mime_type: string; checksum_sha256: string; project_id?: number; folder_id?: string; title?: string; description?: string; alt_text?: string; tags?: string[] }) =>
    apiClient.post<AssetResponse>(`/api/v1/asset-library/finalize-upload`, data),

  // Folders
  listFolders: (params?: { project_id?: number; parent_id?: string }) =>
    apiClient.get<FolderResponse[]>('/api/v1/asset-library/folders', { params }),
  createFolder: (data: { name: string; description?: string; color?: string; parent_id?: string }, project_id?: number) =>
    apiClient.post<FolderResponse>('/api/v1/asset-library/folders', data, { params: { project_id } }),

  // Collections
  listCollections: (params?: { project_id?: number }) =>
    apiClient.get<CollectionResponse[]>('/api/v1/asset-library/collections', { params }),
  createCollection: (data: { name: string; description?: string; is_public?: boolean }, project_id?: number) =>
    apiClient.post<CollectionResponse>('/api/v1/asset-library/collections', data, { params: { project_id } }),
  addToCollection: (collectionId: string, assetId: string) =>
    apiClient.post<{ message: string; item_id: string }>(`/api/v1/asset-library/collections/${collectionId}/items`, { asset_id: assetId }),
  listCollectionAssets: (collectionId: string) =>
    apiClient.get(`/api/v1/asset-library/collections/${collectionId}/assets`),
  removeCollectionItem: (collectionId: string, itemId: string) =>
    apiClient.delete(`/api/v1/asset-library/collections/${collectionId}/items/${itemId}`),
};
