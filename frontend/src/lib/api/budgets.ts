import { apiClient } from './core';

export type ScanType = 'quick' | 'comprehensive' | 'competitor';

export interface BudgetEstimateRequest {
  project_id: number;
  scan_type: ScanType;
  max_pages?: number;
  include_acs?: boolean;
  include_faq_snippets?: boolean;
}

export interface BudgetEstimateBreakdownItem {
  type?: string;
  name?: string;
  order?: number;
  estimated_credits: number;
  [key: string]: unknown;
}

export interface BudgetEstimateResponse {
  project_id: number;
  scan_type: ScanType | string;
  estimated_credits: number;
  breakdown: BudgetEstimateBreakdownItem[];
}

export interface BudgetReservation {
  reservation_key: string;
  project_id: number;
  envelope_id: string;
  reserved: number;
  committed: number;
  refunded: number;
  status: string;
  expires_at: string;
  purpose?: string | null;
  created_at?: string;
  updated_at?: string;
}

export const budgetsApi = {
  estimate: (projectId: number, scanType: ScanType, options?: Partial<Omit<BudgetEstimateRequest, 'project_id' | 'scan_type'>>) =>
    apiClient.post<BudgetEstimateResponse>(
      `/api/v1/budgets/estimate`,
      {
        project_id: projectId,
        scan_type: scanType,
        ...(options || {}),
      }
    ),
  listReservations: (params?: { project_id?: number; status?: string; limit?: number; offset?: number }) =>
    apiClient.get<BudgetReservation[]>(`/api/v1/budgets/dashboard/reservations`, { params: params || {} }),
};
