// Centralized UI and networking constants

// React Query defaults
export const QUERY_STALE_TIME_MS = 5 * 60 * 1000; // 5 minutes
export const QUERY_MAX_RETRIES = 3;
export const QUERY_RETRY_DELAY = (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000);

export const MUTATION_MAX_RETRIES = 1;

// Notifications polling
export const NOTIFICATIONS_POLL_MS = 60_000; // 60s

// Session
export const DEFAULT_SESSION_TIMEOUT_MINUTES = 30; // overridden by NEXT_PUBLIC_SESSION_TIMEOUT_MINUTES
export const MIN_SESSION_TIMEOUT_MINUTES = 5;

// DCS & Scans UI timings
export const RECENT_SCANS_STALE_TIME_MS = 30_000; // 30s

// Market Explorer polling
export const MARKET_EXPLORER_PROGRESS_MS = 3_000; // 3s

// Client-side rate limits (UX protection; backend enforces real limits)
export const RATE_LIMIT_SCAN_MAX = 3;
export const RATE_LIMIT_SCAN_WINDOW_MS = 10_000; // 10s

export const RATE_LIMIT_PAYMENT_MAX = 2;
export const RATE_LIMIT_PAYMENT_WINDOW_MS = 10_000; // 10s

export const RATE_LIMIT_RANK_MAX = 5;
export const RATE_LIMIT_RANK_WINDOW_MS = 10_000; // 10s
