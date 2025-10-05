from __future__ import annotations

import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import random

from app.db.session import SessionLocal
from app.auth import actions as auth_actions
from app.services.gateway_service import call_provider_internal
from app.models.ai_competitor_candidate import AICompetitorCandidate
from app.services.data_banks import get_or_fetch_external_api_payload
from app.services.scans_events import publish_scan_update
from app.services.metrics import (
    EXT_CALLS,
    CACHE_SRC,
    AI_SUGGEST_REQ,
    AI_CANDS,
    AI_CACHE_HIT,
    AI_DURATION,
)


def _params_hash(params: Dict[str, Any]) -> str:
    """Compute params hash for caching."""
    key = "|".join(str(v) for v in sorted(params.values()))
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _normalize_params(project_id: int, seed_domain: str, opts: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize parameters for consistency."""
    return {
        'project_id': project_id,
        'seed_domain': seed_domain,
        'locale': opts.get('locale', 'en-US'),
        'device': opts.get('device', 'desktop'),
        'scoring_version': 'scoring_v1',
        'max_candidates': opts.get('max_candidates', 50),
    }


@AI_DURATION.time()
def suggest_competitors(
    user_email: str,
    project_id: int,
    seed_domain: str,
    opts: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """Suggest competitors using hybrid signals with governance.

    Feature-flagged rollout; idempotent writes per project.
    """
    opts = opts or {}
    db = SessionLocal()
    try:
        user = auth_actions.get_user_by_email(db, email=user_email)
        if not user:
            raise ValueError("USER_NOT_FOUND")

        p = _normalize_params(project_id, seed_domain, opts)
        ph = _params_hash(p)
        cache_key = f"ai_competitors:{ph}"
        ttl = timedelta(days=7)

        # Check cache
        cache_hit = False
        # For now, use a simple in-memory cache; in production, use Redis or DB
        # TODO: Implement proper cache check
        if not opts.get('force_refresh', False) and cache_hit:
            AI_CACHE_HIT.inc()
            CACHE_SRC.labels(provider='ai_competitors', endpoint='suggest', source='cache').inc()
            publish_scan_update(
                project_id=project_id,
                scan_id=opts.get('scan_id', 'ai_competitors'),
                payload={
                    "type": "cache_hit",
                    "module": "ai_competitors",
                    "age_s": 0,  # TODO: actual age
                }
            )
            # TODO: Read from cache/DB
            return []

        AI_SUGGEST_REQ.labels(p['scoring_version']).inc()

        # Emit progress
        publish_scan_update(
            project_id=project_id,
            scan_id=opts.get('scan_id', 'ai_competitors'),
            payload={
                "type": "scan_progress",
                "stage": "ai_competitors_generating",
                "queries": 10,  # TODO: actual count
            }
        )

        # Upstream pulls (mock for now)
        # TODO: Implement real pulls
        serp_data = _mock_serp_pull(project_id, seed_domain, p)
        kw_data = _mock_keywords_pull(project_id, seed_domain, p)
        bl_data = _mock_backlinks_pull(project_id, seed_domain, p)

        # Aggregate candidates
        candidates = _aggregate_candidate_domains(serp_data)

        # Build features
        features = _build_features(candidates, kw_data, bl_data)

        # Score candidates
        scored = _score_candidates(features, p['scoring_version'])

        # Convert to rows
        rows = _to_rows(project_id, scored, p['scoring_version'])

        # Upsert to DB
        _upsert_ai_candidates(db, rows)

        AI_CANDS.labels(p['scoring_version']).inc(len(rows))

        # Write cache
        # TODO: Write to cache

        # Emit ready
        publish_scan_update(
            project_id=project_id,
            scan_id=opts.get('scan_id', 'ai_competitors'),
            payload={
                "type": "scan_progress",
                "stage": "AI_COMPETITORS_READY",
                "count": len(rows),
            }
        )

        return rows[:p['max_candidates']]

    finally:
        db.close()


def _mock_serp_pull(project_id: int, seed_domain: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Mock SERP pull."""
    # TODO: Real implementation
    return {"result": [{"organic": [{"url": f"https://{seed_domain}/page1", "position": 1}]}]}


def _mock_keywords_pull(project_id: int, seed_domain: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Mock keywords pull."""
    # TODO: Real implementation
    return {"keywords": ["keyword1", "keyword2"]}


def _mock_backlinks_pull(project_id: int, seed_domain: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Mock backlinks pull."""
    # TODO: Real implementation
    return {"backlinks": [{"domain": "competitor.com"}]}


def _aggregate_candidate_domains(serp_data: Dict[str, Any]) -> List[str]:
    """Aggregate candidate domains from SERP data."""
    candidates = set()
    for result in serp_data.get("result", []):
        for item in result.get("organic", []):
            url = item.get("url", "")
            if url.startswith("http"):
                domain = url.split("/")[2]
                if domain != serp_data.get("seed_domain"):
                    candidates.add(domain)
    return list(candidates)


def _build_features(candidates: List[str], kw_data: Dict[str, Any], bl_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Build features for each candidate."""
    features = {}
    for candidate in candidates:
        features[candidate] = {
            "keyword_overlap": random.randint(0, 10),  # TODO: Real calculation
            "backlink_overlap": random.randint(0, 10),  # TODO: Real calculation
        }
    return features


def _score_candidates(features: Dict[str, Dict[str, Any]], version: str) -> Dict[str, float]:
    """Score candidates based on features."""
    scores = {}
    for candidate, feats in features.items():
        score = (feats["keyword_overlap"] + feats["backlink_overlap"]) / 2.0
        scores[candidate] = min(100, score)
    return scores


def _to_rows(project_id: int, scored: Dict[str, float], version: str) -> List[Dict[str, Any]]:
    """Convert scored candidates to DB rows."""
    rows = []
    for candidate, score in scored.items():
        rows.append({
            "project_id": project_id,
            "candidate_domain": candidate,
            "score": score,
            "scoring_version": version,
            "rationale_json": {"keyword_overlap": 5, "backlink_overlap": 5},  # TODO
            "provenance_json": {"sources": ["serp", "keywords", "backlinks"]},  # TODO
            "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
        })
    return rows


def _upsert_ai_candidates(db: SessionLocal, rows: List[Dict[str, Any]]) -> None:
    """Upsert AI competitor candidates to DB."""
    for row in rows:
        candidate = AICompetitorCandidate(
            project_id=row["project_id"],
            candidate_domain=row["candidate_domain"],
            score=row["score"],
            scoring_version=row["scoring_version"],
            rationale_json=row["rationale_json"],
            provenance_json=row["provenance_json"],
            expires_at=row["expires_at"],
        )
        db.merge(candidate)  # Upsert
    db.commit()




