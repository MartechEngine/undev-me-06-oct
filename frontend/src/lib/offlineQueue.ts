/**
 * Scaffold: Offline event queue (not wired yet).
 * Buffers items when offline/unavailable and drains on demand.
 */
export type QueueItem<T> = T;

export function createOfflineQueue<T>() {
  const q: T[] = [];

  function enqueue(item: QueueItem<T>) {
    q.push(item);
  }

  function drain(handler: (item: T) => void) {
    while (q.length) {
      const it = q.shift() as T;
      try {
        handler(it);
      } catch {
        // keep going; scaffold intentionally swallows errors
      }
    }
  }

  function size() {
    return q.length;
  }

  return { enqueue, drain, size };
}
