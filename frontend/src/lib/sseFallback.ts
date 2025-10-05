/**
 * Scaffold: SSE fallback utilities (not wired yet).
 * Provides a Redis-less fallback mechanism for event delivery
 * when the primary SSE backend is unavailable.
 */
export function sendEventFallback(_channel: string, _event: Record<string, unknown>): boolean {
  // TODO: implement DB polling or in-memory fanout fallback
  return false;
}
