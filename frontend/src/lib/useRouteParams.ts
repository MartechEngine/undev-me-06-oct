"use client";
import { useParams } from 'next/navigation';

/**
 * Typed wrapper around Next.js useParams for app router.
 * Example: const { projectId } = useRouteParams<{ projectId: string }>();
 */
export function useRouteParams<T extends Record<string, string>>() {
  const params = useParams();
  // Next.js returns Readonly<Record<string, string | string[]>>; narrow to string-only keys used by caller
  return params as unknown as T;
}

/**
 * Parse a route param value into a number safely.
 * Returns undefined if input is falsy or NaN.
 */
export function parseNumberParam(value: string | undefined, defaultValue?: number): number | undefined {
  if (!value) return defaultValue;
  const n = Number(value);
  return Number.isFinite(n) ? n : defaultValue;
}

/**
 * Convenience hook to parse a specific numeric param.
 * Example: const projectIdNum = useNumericParam('projectId');
 */
export function useNumericParam<K extends string>(key: K): number | undefined {
  const params = useParams() as Readonly<Record<string, string | string[]>>;
  const raw = params?.[key];
  return typeof raw === 'string' ? parseNumberParam(raw) : undefined;
}

/**
 * Convenience hook for the common projectId param.
 */
export function useProjectId(): number | undefined {
  return useNumericParam('projectId');
}
