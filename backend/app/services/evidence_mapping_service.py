"""
Scaffold: Evidence mapping service.

Responsible for translating analyzer_results into issue records and
artifact mappings. Not wired yet.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple


def _severity_from_score(score: float) -> str:
    """Map a 0..1 badness score to severity buckets.

    0 is good, 1 is worst. Conservative thresholds.
    """
    if score >= 0.8:
        return "critical"
    if score >= 0.6:
        return "high"
    if score >= 0.4:
        return "medium"
    if score > 0.2:
        return "low"
    return "trivial"


def map_evidence(analyzer_results: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (issues, artifacts) derived from analyzer_results.

    Minimal implementation:
    - For each rule with score >= 0.4, emit an issue with severity based on score.
    - No artifacts are generated yet.
    """
    issues: List[Dict[str, Any]] = []
    artifacts: List[Dict[str, Any]] = []

    if not isinstance(analyzer_results, dict):
        return issues, artifacts

    for rule_id, payload in analyzer_results.items():
        try:
            score = float((payload or {}).get("score", 0.0))
        except Exception:
            score = 0.0
        if score < 0.4:
            continue
        sev = _severity_from_score(score)
        issues.append({
            "id": rule_id,
            "name": rule_id.replace("_", " ").title(),
            "pillar": "unknown",
            "severity": sev,
            "freshness_state": "fresh",
            "affected_pages_count": 0,
            "description": f"Rule {rule_id} reported a high score ({score:.2f}).",
            "suggested_actions": [],
        })

    return issues, artifacts
