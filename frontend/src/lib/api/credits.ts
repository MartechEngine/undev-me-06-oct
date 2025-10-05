import { apiClient } from './core';

export interface CreditBalance { balance: number; currency?: string }
export interface CreditLedgerEntry {
  id: string | number;
  user_id: string | number;
  amount: number;
  transaction_type: string;
  description?: string;
  created_at: string;
}
export interface CreditPack {
  id: string | number;
  sku: string;
  name: string;
  credits_awarded: number;
  currency: string;
  price_subunits: number;
  bonus_percentage: number;
  is_active: boolean;
}
export interface ReserveResponse {
  reservation: {
    id: number;
    reservation_key: string;
    user_id: number;
    reserved_amount: number;
    committed_amount: number;
    refunded_amount: number;
    status: string;
    expires_at: string;
    meta: Record<string, unknown>;
    created_at: string;
    updated_at?: string | null;
  };
  available: number;
  balance: number;
}
export interface ReservationMutationResponse {
  reservation: ReserveResponse['reservation'];
  balance: number;
}
export interface ConsumeResponse { balance: number }

export const creditsApi = {
  balance: () => apiClient.get<CreditBalance>('/api/v1/credits/balance'),
  ledger: (skip = 0, limit = 100) =>
    apiClient.get<CreditLedgerEntry[]>('/api/v1/credits/ledger', { params: { skip, limit } }),
  reserve: (payload: { reservation_key: string; amount: number; ttl_seconds?: number; meta?: Record<string, unknown> }) =>
    apiClient.post<ReserveResponse>('/api/v1/credits/reserve', payload),
  commit: (payload: { reservation_key: string; amount?: number | null }) =>
    apiClient.post<ReservationMutationResponse>('/api/v1/credits/commit', payload),
  refund: (payload: { reservation_key: string; amount?: number | null }) =>
    apiClient.post<ReservationMutationResponse>('/api/v1/credits/refund', payload),
  consume: (payload: { amount: number; description?: string }) =>
    apiClient.post<ConsumeResponse>('/api/v1/credits/consume', payload),
};

export const creditPacksApi = {
  list: (only_active = true) =>
    apiClient.get<CreditPack[]>('/api/v1/credit-packs/', { params: { only_active } }),
};
