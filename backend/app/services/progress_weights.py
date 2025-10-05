"""
Scaffold: Progress weighting utilities.

Compute weighted progress based on estimated duration/credits rather than
simple task counts. Not wired yet.
"""
from __future__ import annotations

from typing import Iterable, Mapping


def weighted_progress(subtasks: Iterable[Mapping[str, float]]) -> float:
    """Compute progress percentage from subtasks using weights.

    Each subtask mapping may contain:
      - weight: float (credits/duration weight)
      - completed: 0.0..1.0 (fraction done)
    Returns value in 0..100.
    """
    total_weight = 0.0
    done = 0.0
    for t in subtasks:
        w = float(t.get("weight", 0.0))
        c = float(t.get("completed", 0.0))
        total_weight += w
        done += w * c
    if total_weight <= 0.0:
        return 0.0
    return max(0.0, min(100.0, (done / total_weight) * 100.0))
