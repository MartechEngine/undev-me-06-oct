import { apiClient } from './core';
import type { PaymentGatewaysResponse, PaymentOrderOut } from '@/lib/api';

export const paymentsApi = {
  createOrder: (data: Record<string, unknown>) => {
    let key: string;
    if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
      key = (crypto as unknown as { randomUUID: () => string }).randomUUID();
    } else {
      const array = new Uint8Array(16);
      try {
        const cryptoMethods = crypto as Record<string, unknown>;
        if (typeof cryptoMethods.getRandomValues === 'function') {
          (cryptoMethods.getRandomValues as (array: Uint8Array) => void)(array);
          key = Array.from(array, (b) => b.toString(16).padStart(2, '0')).join('');
        } else {
          throw new Error('Crypto API not available');
        }
      } catch {
        console.warn('WARNING: Using insecure random generation for idempotency key');
        key = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}-${Math.random().toString(36).substr(2, 9)}`;
      }
    }
    return apiClient.post<PaymentOrderOut>('/api/v1/payments/order', data, {
      headers: { 'Idempotency-Key': key },
    });
  },
  verify: (gateway: string, data: Record<string, unknown>) =>
    apiClient.post<{ success: boolean }>(`/api/v1/payments/verify/${gateway}`, data),
  gateways: () => apiClient.get<PaymentGatewaysResponse>('/api/v1/payments/gateways'),
};
