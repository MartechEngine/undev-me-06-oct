from __future__ import annotations

import hashlib
import json
from urllib.parse import urlparse, urlunparse

import idna  # requires 'idna' in requirements

BLOCKLIST = {
    "key",
    "token",
    "auth",
    "signature",
    "timestamp",
    "nonce",
    # Internal control params (should not affect canonical identity)
    "_use_conditional",
    "_if_none_match",
}


def _normalize_url(u: str) -> str:
    if not u:
        return u
    if not (u.startswith("http://") or u.startswith("https://")):
        u = "https://" + u
    p = urlparse(u)
    host = idna.encode(p.hostname or "").decode("ascii").lower()
    path = (p.path or "/").rstrip("/") or "/"
    return urlunparse(("https", host, path, "", "", ""))


def _scrub(o):
    if isinstance(o, dict):
        # sort keys; drop blocklisted fields
        return {k: _scrub(v) for k, v in sorted(o.items()) if k not in BLOCKLIST}
    if isinstance(o, list):
        return [_scrub(v) for v in o]
    if isinstance(o, str):
        return " ".join(o.strip().split())
    return o


def canonical_params(provider: str, endpoint: str, params: dict) -> dict:
    p = (provider or "").lower()
    e = endpoint
    norm = _scrub(dict(params or {}))
    if p == "psi":
        norm = {"url": _normalize_url(norm.get("url", "")), "strategy": norm.get("strategy", "mobile")}
    elif p == "serp":
        # Accept synonyms used by callers
        q = norm.get("query") or norm.get("keyword") or ""
        loc = norm.get("location_id")
        if loc is None:
            loc = norm.get("location_code")
        norm = {
            "query": q,
            "location_id": loc,
            "device": norm.get("device", "desktop"),
        }
    elif p == "keywords":
        terms = sorted(norm.get("seed_terms", []))
        norm = {"seed_terms": terms, "locale": norm.get("locale", "en-US"), "device": norm.get("device", "desktop")}
    elif p == "backlinks":
        norm = {"domain": (norm.get("domain") or "").lower(), "scope": norm.get("scope", "domain")}
    return {"provider": p, "endpoint": e, "params": norm}


def params_hash(canon: dict) -> str:
    blob = json.dumps(canon, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:32]




