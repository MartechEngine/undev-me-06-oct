import { apiClient } from './core';

export interface ScanAccepted {
  msg: string;
  scan_id: string;
}

export interface RecentScanItem {
  scan_id: string;
  status: string;
  created_at: string;
  completed_at?: string | null;
  dcs_score?: number | null;
}

export interface RecentScansResponse { scans: RecentScanItem[] }

export const scansApi = {
  create: (projectId: number, scan_type: string, target: string) =>
    apiClient.post<ScanAccepted>(`/api/v1/scans/projects/${projectId}/scan`, { scan_type, target }),
  recent: (projectId: number) =>
    apiClient.get<RecentScansResponse>(`/api/v1/scans/projects/${projectId}/scans/recent`),
  status: (projectId: number, scanId: string) =>
    apiClient.get<{
      scan_id: string;
      project_id: number;
      scan_type: string;
      target_url: string;
      current_stage: string;
      progress_percentage: number;
      queued_at?: string | null;
      started_at?: string | null;
      completed_at?: string | null;
      estimated_credits?: number | null;
      reserved_credits?: number | null;
      consumed_credits?: number | null;
      error_details?: string | null;
    }>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/status`),
  cancel: (projectId: number, scanId: string) =>
    apiClient.post<{ success: boolean; scan_id: string; status: string }>(`/api/v1/scans/projects/${projectId}/scans/${scanId}/cancel`, {}),
};
