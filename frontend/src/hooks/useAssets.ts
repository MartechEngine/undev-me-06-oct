import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import type {
  AssetResponse,
  FolderResponse,
  CollectionResponse,
  AssetUploadResponse,
  SignedUrlResponse,
} from '@/lib/api';

export const useAssets = (params?: {
  project_id?: number;
  folder_id?: string;
  asset_type?: string;
  status?: string;
  search?: string;
  tags?: string; // comma separated
  favorites_only?: boolean;
  limit?: number;
  offset?: number;
}) => {
  return useQuery({
    queryKey: ['assetLibrary', 'assets', params],
    queryFn: () => api.assetLibrary.listAssets(params),
    select: (response: { data: AssetResponse[] }) => response.data,
  });
};

export const useAsset = (assetId?: string) => {
  return useQuery({
    queryKey: ['assetLibrary', 'asset', assetId],
    queryFn: () => api.assetLibrary.getAsset(assetId as string),
    select: (response: { data: AssetResponse }) => response.data,
    enabled: !!assetId,
  });
};

export const useUploadAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (form: FormData) => api.assetLibrary.upload(form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
    },
  });
};

export const useUpdateAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ assetId, data }: { assetId: string; data: Partial<{ title: string; description: string; alt_text: string; tags: string[]; folder_id?: string; is_favorite?: boolean }> }) =>
      api.assetLibrary.updateAsset(assetId, data),
    onSuccess: (_resp, { assetId }) => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'asset', assetId] });
    },
  });
};

export const useDeleteAsset = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (assetId: string) => api.assetLibrary.deleteAsset(assetId),
    onSuccess: (_resp, assetId) => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'assets'] });
      queryClient.removeQueries({ queryKey: ['assetLibrary', 'asset', assetId] });
    },
  });
};

export const useListFolders = (params?: { project_id?: number; parent_id?: string }) => {
  return useQuery({
    queryKey: ['assetLibrary', 'folders', params],
    queryFn: () => api.assetLibrary.listFolders(params),
    select: (response: { data: FolderResponse[] }) => response.data,
  });
};

export const useCreateFolder = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ data, project_id }: { data: { name: string; description?: string; color?: string; parent_id?: string }; project_id?: number }) =>
      api.assetLibrary.createFolder(data, project_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'folders'] });
    },
  });
};

export const useListCollections = (params?: { project_id?: number }) => {
  return useQuery({
    queryKey: ['assetLibrary', 'collections', params],
    queryFn: () => api.assetLibrary.listCollections(params),
    select: (response: { data: CollectionResponse[] }) => response.data,
  });
};

export const useCreateCollection = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ data, project_id }: { data: { name: string; description?: string; is_public?: boolean }; project_id?: number }) =>
      api.assetLibrary.createCollection(data, project_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['assetLibrary', 'collections'] });
    },
  });
};
