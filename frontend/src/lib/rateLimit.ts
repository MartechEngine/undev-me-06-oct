// Simple in-memory client-side rate limiter (per-tab)
// Not security — just UX protection to avoid spamming backend

type Bucket = {
  timestamps: number[];
  max: number;
  intervalMs: number;
};

const buckets = new Map<string, Bucket>();

function getBucket(key: string, max: number, intervalMs: number): Bucket {
  const now = Date.now();
  let b = buckets.get(key);
  if (!b) {
    b = { timestamps: [], max, intervalMs };
    buckets.set(key, b);
  } else {
    // Update policy if changed
    b.max = max;
    b.intervalMs = intervalMs;
  }
  // prune old timestamps
  b.timestamps = b.timestamps.filter((t) => now - t < intervalMs);
  return b;
}

export function ensureAllowed(key: string, max: number, intervalMs: number) {
  const now = Date.now();
  const bucket = getBucket(key, max, intervalMs);
  if (bucket.timestamps.length >= bucket.max) {
    const retryAfter = Math.max(0, bucket.intervalMs - (now - bucket.timestamps[0]));
    const seconds = Math.ceil(retryAfter / 1000);
    const err = new Error(`Too many requests. Please wait ${seconds}s and try again.`);
    (err as { code?: string }).code = 'RATE_LIMITED';
    throw err;
  }
  bucket.timestamps.push(now);
}
