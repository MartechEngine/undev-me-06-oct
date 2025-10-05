import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { ensureAllowed } from '@/lib/rateLimit';
import { queryKeys } from '@/lib/queryKeys';
import {
  RATE_LIMIT_PAYMENT_MAX,
  RATE_LIMIT_PAYMENT_WINDOW_MS,
} from '@/lib/constants';
import type { PaymentGatewaysResponse } from '@/lib/api';

export const useCreatePaymentOrder = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (orderData: Record<string, unknown>) =>
      withErrorHandling(async () => {
        ensureAllowed('payments:createOrder', RATE_LIMIT_PAYMENT_MAX, RATE_LIMIT_PAYMENT_WINDOW_MS);
        return api.payments.createOrder(orderData);
      })(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useVerifyPayment = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ gateway, data }: { gateway: string; data: Record<string, unknown> }) =>
      withErrorHandling(async () => {
        ensureAllowed('payments:verify', RATE_LIMIT_PAYMENT_MAX, RATE_LIMIT_PAYMENT_WINDOW_MS);
        return api.payments.verify(gateway, data);
      })(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credits'] });
    },
  });
};

export const usePaymentGateways = () => {
  return useQuery({
    queryKey: ['payments', 'gateways'],
    queryFn: () => api.payments.gateways(),
    select: (response: { data: PaymentGatewaysResponse }) => response.data,
  });
};
