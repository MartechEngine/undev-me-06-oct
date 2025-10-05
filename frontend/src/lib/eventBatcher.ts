/**
 * Scaffold: Event batching utility (not wired yet).
 * Collects events by key and flushes them on a debounce timer.
 */
export type BatchItem<T> = { key: string; payload: T };

export function createEventBatcher<T>(delayMs = 300) {
  let timer: ReturnType<typeof setTimeout> | null = null;
  const bucket = new Map<string, T[]>();

  function enqueue(item: BatchItem<T>) {
    const list = bucket.get(item.key) ?? [];
    list.push(item.payload);
    bucket.set(item.key, list);
    if (!timer) {
      timer = setTimeout(() => {
        timer = null;
      }, delayMs);
    }
  }

  function flush(): Map<string, T[]> {
    const snapshot = new Map(bucket);
    bucket.clear();
    return snapshot;
  }

  return { enqueue, flush };
}
