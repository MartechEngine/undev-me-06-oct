"""
Scaffold: Catalog versioning utilities.

Provides helpers to compute a stable checksum that includes catalog metadata
(scoring_version, pillar/rule weights, enabled flags, and catalog file hash)
plus per-rule scores. Not wired yet.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict
import hashlib
import json


@dataclass(frozen=True)
class CatalogVersionMeta:
    scoring_version: str
    pillar_weights: Dict[str, float]
    rule_weights: Dict[str, float]
    enabled_flags: Dict[str, bool]
    catalog_sha256: str


def compute_catalog_meta(catalog: Any) -> CatalogVersionMeta:
    """Extract catalog metadata in a backend-agnostic way.

    Expects a RuleCatalog-like object with:
      - get_pillar_weights() -> Dict[str, float]
      - get_rules_for_pillar(pillar) -> Iterable[Rule] where Rule has .id, .weight, .enabled
      - scoring_version (attr) and raw_data (attr/dict) if available
    """
    pillar_weights = getattr(catalog, "get_pillar_weights")()
    rule_weights: Dict[str, float] = {}
    enabled_flags: Dict[str, bool] = {}

    for pillar in pillar_weights.keys():
        for r in getattr(catalog, "get_rules_for_pillar")(pillar):
            rid = getattr(r, "id", None)
            if not rid:
                # Skip unnamed rules in scaffold mode
                continue
            rule_weights[rid] = float(getattr(r, "weight", 0.0))
            enabled_flags[rid] = bool(getattr(r, "enabled", True))

    raw_data = getattr(catalog, "raw_data", {})
    try:
        raw_json = json.dumps(raw_data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    except Exception:
        raw_json = b"{}"
    catalog_sha256 = hashlib.sha256(raw_json).hexdigest()

    return CatalogVersionMeta(
        scoring_version=str(getattr(catalog, "scoring_version", "unknown")),
        pillar_weights=pillar_weights,
        rule_weights=rule_weights,
        enabled_flags=enabled_flags,
        catalog_sha256=catalog_sha256,
    )


def compute_checksum(meta: CatalogVersionMeta, per_rule_scores: Dict[str, float]) -> str:
    """Compute a deterministic checksum including catalog meta and per-rule scores."""
    payload = {
        "scoring_version": meta.scoring_version,
        "pillar_weights": meta.pillar_weights,
        "rule_weights": meta.rule_weights,
        "enabled_flags": meta.enabled_flags,
        "catalog_sha256": meta.catalog_sha256,
        "scores": per_rule_scores,
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()
