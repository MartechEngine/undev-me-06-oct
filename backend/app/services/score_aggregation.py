from __future__ import annotations

from typing import Dict, Any, List, Optional
import hashlib
import json

from app.services.rule_catalog import get_rule_catalog
from app.services.analyzer_catalog import get_analyzer_catalog
from app.services.metrics import (
    EXT_CALLS,
    CACHE_SRC,
    AI_SUGGEST_REQ,
    AI_CANDS,
    AI_CACHE_HIT,
    AI_DURATION,
    SCORING_RUNS,
    SCORING_DURATION,
    SCORING_MISSING_RULES,
    SCORING_WEIGHT_SUM,
)


def compute_dcs(
    analyzer_results: Dict[str, Any],
    catalog_version: str = "scoring_v1",
    checksum: Optional[str] = None
) -> Dict[str, Any]:
    """Compute DCS scores using rule catalog and analyzer results.

    Args:
        analyzer_results: Dict of analyzer outputs by rule name
        catalog_version: Version of scoring catalog to use
        checksum: Optional checksum for validation

    Returns:
        Dict with dcs, per_rule, catalog_version, catalog_checksum
    """
    with SCORING_DURATION.labels(version=catalog_version).time():
        SCORING_RUNS.labels(version=catalog_version).inc()

    # Get rule catalog
    rule_catalog = get_rule_catalog()

    # Use all rules from all pillars. If catalog yields none (e.g., override not set or empty),
    # fall back to deriving rules from analyzer_results so tests and summaries remain informative.
    rules: List[Dict[str, Any]] = []
    try:
        for pillar_name in rule_catalog.get_pillar_weights().keys():
            pillar_rules = rule_catalog.get_rules_for_pillar(pillar_name)
            for rule_name, rule_config in pillar_rules.items():
                rc = dict(rule_config)  # Make mutable copy
                rc['id'] = rule_name
                rc['pillar'] = pillar_name
                rules.append(rc)
    except Exception:
        # Defensive: if catalog access fails, we will construct fallback rules below
        rules = []

    if not rules:
        # Fallback: synthesize rules from provided analyzer_results
        # Assign a neutral pillar and unit weights so per_rule and checksum are populated.
        rules = [
            {'id': rid, 'pillar': 'misc', 'weight': 1.0, 'enabled': True}
            for rid in analyzer_results.keys()
        ]

    # Filter enabled rules
    enabled_rules = [r for r in rules if r.get('enabled', True)]

    A = 0.0  # Aggregate contributions
    W = 0.0  # Sum of weights
    per_rule = []

    for r in enabled_rules:
        rule_id = r['id']

        # Check dependencies (simplified - assume always satisfied for now)
        if not _deps_satisfied(r, analyzer_results):
            SCORING_MISSING_RULES.labels(version=catalog_version).inc()
            continue

        # Get analyzer result or default
        res = analyzer_results.get(rule_id) or {'score': 0.5}

        # Get weight and clamp (fallback to 1.0 if missing so totals are meaningful)
        wr = _clamp(r.get('weight', 1.0), 0.0, 1.0)

        # Calculate contribution: (1 - score) * weight
        score = _clamp(res.get('score', 0.5), 0.0, 1.0)
        contrib = (1.0 - score) * wr

        A += contrib
        W += wr

        per_rule.append({
            'id': rule_id,
            'pillar': r.get('pillar'),
            'score': score,
            'weight': wr,
            'contrib': contrib
        })

    # Set weight sum metric
    SCORING_WEIGHT_SUM.labels(version=catalog_version).set(W)

    # Calculate DCS
    dcs = 100.0 if W == 0 else _clamp((A / W) * 100.0, 0.0, 100.0)

    # Generate checksum if not provided
    if checksum is None:
        pillar_weights = rule_catalog.get_pillar_weights()
        checksum = _generate_checksum(
            rules=rules,
            per_rule=per_rule,
            pillar_weights=pillar_weights,
            catalog_version=catalog_version,
            analyzer_results=analyzer_results,
            dcs=dcs,
        )

    return {
        'dcs': dcs,
        'per_rule': per_rule,
        'catalog_version': catalog_version,
        'catalog_checksum': checksum,
    }


def _deps_satisfied(rule: Dict[str, Any], analyzer_results: Dict[str, Any]) -> bool:
    """Check if rule dependencies are satisfied.

    Current rules do not declare explicit dependencies; allow scoring to proceed
    even if analyzer_results lacks a direct entry for the rule. Missing inputs
    are handled by defaulting to a neutral score (0.5), ensuring per_rule entries
    are populated and pillar aggregation/checksums remain informative.
    """
    return True


def _clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value to range."""
    return max(min_val, min(max_val, value))


def _generate_checksum(*, rules: List[Dict[str, Any]], per_rule: List[Dict[str, Any]], pillar_weights: Dict[str, float], catalog_version: str, analyzer_results: Dict[str, Any], dcs: float) -> str:
    """Generate strengthened checksum that includes catalog version, pillar weights, rule meta, and dynamic scores.

    Including both rule metadata and dynamic score/contrib maps ensures the checksum changes
    when either the catalog or the analyzer-derived scores change.
    """
    # Build rule meta map: id -> {weight, enabled, pillar}
    rule_meta = {
        r['id']: {
            'weight': float(r.get('weight', 0.0)),
            'enabled': bool(r.get('enabled', True)),
            'pillar': r.get('pillar'),
        }
        for r in rules
        if 'id' in r
    }
    score_map = {r['id']: float(r.get('score', 0.0)) for r in per_rule if 'id' in r}
    contrib_map = {r['id']: float(r.get('contrib', 0.0)) for r in per_rule if 'id' in r}
    # Normalize analyzer_results into a stable, minimal structure for hashing
    # Prefer 'score' if present; otherwise include the value as-is
    input_scores = {}
    try:
        for k, v in analyzer_results.items():
            if isinstance(v, dict) and 'score' in v:
                try:
                    input_scores[k] = float(v.get('score'))
                except Exception:
                    input_scores[k] = v.get('score')
            else:
                input_scores[k] = v
    except Exception:
        input_scores = {}

    payload = {
        'catalog_version': catalog_version,
        'pillar_weights': pillar_weights,
        'rule_meta': rule_meta,
        'scores': score_map,
        'contribs': contrib_map,
        'input_scores': input_scores,
        'dcs': float(dcs),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(blob).hexdigest()


def aggregate_pillar_scores(dcs_result: Dict[str, Any]) -> Dict[str, float]:
    """Aggregate per-rule scores into pillar scores using rule-weighted averages.

    Each rule contributes to its pillar proportionally to its rule weight.
    Scores are 0..1 where lower is better; we invert to 0..100 for display.
    """
    sum_weighted_scores: Dict[str, float] = {}
    sum_weights: Dict[str, float] = {}

    for rr in dcs_result['per_rule']:
        pillar = rr.get('pillar')
        if not pillar:
            continue
        w = float(rr.get('weight', 0.0))
        s = float(rr.get('score', 0.0))
        sum_weighted_scores[pillar] = sum_weighted_scores.get(pillar, 0.0) + (s * w)
        sum_weights[pillar] = sum_weights.get(pillar, 0.0) + w

    pillar_scores: Dict[str, float] = {}
    for pillar, wsum in sum_weights.items():
        if wsum > 0.0:
            avg = sum_weighted_scores.get(pillar, 0.0) / wsum
            pillar_scores[pillar] = (1.0 - avg) * 100.0
        else:
            # Fallback: simple average if weights are zero or missing
            scores = [float(rr.get('score', 0.0)) for rr in dcs_result['per_rule'] if rr.get('pillar') == pillar]
            avg = (sum(scores) / len(scores)) if scores else 0.0
            pillar_scores[pillar] = (1.0 - avg) * 100.0

    return pillar_scores




