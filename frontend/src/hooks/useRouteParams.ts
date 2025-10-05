"use client";
import { useParams } from 'next/navigation';

// Generic typed params helper
export function useRouteParams<T extends Record<string, string>>() {
  const params = useParams();
  return params as unknown as T;
}

export function useNumberParam(paramName: string): number | undefined {
  const params = useParams();
  const raw = (params as Record<string, unknown>)[paramName];
  const s = typeof raw === 'string' ? raw : undefined;
  const n = s ? parseInt(s, 10) : NaN;
  return Number.isFinite(n) ? n : undefined;
}

export function useProjectIdParam(): number | undefined {
  return useNumberParam('projectId');
}
