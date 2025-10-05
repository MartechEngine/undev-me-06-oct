/**
 * Scaffold: Progress weighting utilities (not wired yet).
 * Mirrors backend logic to compute weighted progress percentage.
 */
export type WeightedSubtask = { weight: number; completed: number };

export function weightedProgress(subtasks: WeightedSubtask[]): number {
  let total = 0;
  let done = 0;
  for (const t of subtasks) {
    const w = Number(t.weight) || 0;
    const c = Number(t.completed) || 0;
    total += w;
    done += w * c;
  }
  if (total <= 0) return 0;
  const pct = (done / total) * 100;
  return Math.max(0, Math.min(100, pct));
}
