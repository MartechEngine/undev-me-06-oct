import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { queryKeys } from '@/lib/queryKeys';

// Credits hooks
export const useCreditBalance = () => {
  return useQuery({
    queryKey: queryKeys.credits.balance,
    queryFn: () => api.credits.balance(),
    select: (response: { data: unknown }) => response.data,
  });
};

export const useCreditLedger = (skip = 0, limit = 100) => {
  return useQuery({
    queryKey: queryKeys.credits.ledger({ skip, limit }),
    queryFn: () => api.credits.ledger(skip, limit),
    select: (response: { data: unknown }) => response.data,
  });
};

// Credit reservation hooks
export const useReserveCredits = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { reservation_key: string; amount: number; ttl_seconds?: number; meta?: Record<string, unknown> }) => {
      const res = await api.credits.reserve(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useCommitCredits = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { reservation_key: string; amount?: number | null }) => {
      const res = await api.credits.commit(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useRefundCredits = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { reservation_key: string; amount?: number | null }) => {
      const res = await api.credits.refund(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

export const useConsumeCredits = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { amount: number; description?: string }) => {
      const res = await api.credits.consume(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.credits.root });
    },
  });
};

// Credit Packs hooks
export const useCreditPacks = (onlyActive = true) => {
  return useQuery({
    queryKey: ['credit-packs', { onlyActive }],
    queryFn: () => api.creditPacks.list(onlyActive),
    select: (response: { data: unknown }) => response.data,
  });
};
