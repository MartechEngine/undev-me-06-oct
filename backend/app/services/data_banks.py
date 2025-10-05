from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from typing import Optional, Callable, Tuple

from sqlalchemy.orm import Session
from app.core.config import settings

from app.models.external_api_payload import ExternalApiPayload
from app.models.page_asset import PageAsset
from app.models.scan_result import ScanResult
from app.services.object_keys import (
    key_raw_json,
    key_facts_json,
    key_screenshot,
    key_manifest,
    sidecar_meta_key,
)
from app.services.storage import get_storage_raw, get_storage_project, GCSStorage
from app.services.ttl_policy import (
    provider_ttl,
    is_fresh,
    remaining_ttl_seconds,
    iso_utc,
    now_utc,
)
from app.services.metrics import FACTS_WRITES, CACHE_SRC, EXTERNAL_PAYLOAD_WRITES, CACHE_AGE_SECONDS, STORAGE_OPERATIONS
from app.services.params_hash import canonical_params, params_hash as make_params_hash
from app.services.singleflight import single_flight_auto


# ---------- External API payloads (global raw) ----------

def store_external_api_payload(
    db: Session,
    *,
    provider: str,
    endpoint: str,
    params_hash: str,
    payload: dict,
    fetched_at: datetime,
    ttl_expires_at: Optional[datetime] = None,
    owner_project_id: Optional[int] = None,
    license_enforced: bool = True,
    cost_units: int = 0,
    cost_cents: int = 0,
) -> ExternalApiPayload:
    """Persist a raw JSON payload to the raw store and insert DB row.
    Returns the created ExternalApiPayload row.
    """
    store = get_storage_raw()
    key, _ = key_raw_json(provider, endpoint, params_hash, fetched_at)

    # Deterministic bytes for checksum
    data_bytes = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    checksum = hashlib.sha256(data_bytes).hexdigest()

    # Idempotency: if a row already exists for the same logical payload, return it
    existing = (
        db.query(ExternalApiPayload)
        .filter(
            ExternalApiPayload.provider == provider,
            ExternalApiPayload.endpoint == endpoint,
            ExternalApiPayload.params_hash == params_hash,
            ExternalApiPayload.checksum_sha256 == checksum,
        )
        .order_by(ExternalApiPayload.fetched_at.desc())
        .first()
    )
    if existing is not None:
        return existing

    # Write payload
    uri = store.put_json(key, payload)

    # Sidecar metadata next to object
    # Compute TTL expiry if not supplied
    if ttl_expires_at is None:
        ttl_expires_at = fetched_at + provider_ttl(provider)

    meta = {
        "provider": provider,
        "endpoint": endpoint,
        "params_hash": params_hash,
        "checksum_sha256": checksum,
        "content_type": "application/json",
        "bytes": len(data_bytes),
        "fetched_at": fetched_at.isoformat(),
        "ttl_expires_at": ttl_expires_at.isoformat(),
        "license_enforced": bool(license_enforced),
        "owner_project_id": owner_project_id,
    }
    store.put_json(sidecar_meta_key(key), meta)

    row = ExternalApiPayload(
        provider=provider,
        endpoint=endpoint,
        params_hash=params_hash,
        fetched_at=fetched_at,
        ttl_expires_at=ttl_expires_at,
        license_enforced=license_enforced,
        gcs_uri=uri,
        checksum_sha256=checksum,
        owner_project_id=owner_project_id,
        cost_units=cost_units,
        cost_cents=cost_cents,
        derived_metrics={},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    try:
        EXTERNAL_PAYLOAD_WRITES.labels(provider=provider, endpoint=endpoint).inc()
    except Exception:
        pass
    return row


def store_external_api_payload_from_params(
    db: Session,
    *,
    provider: str,
    endpoint: str,
    params: dict,
    payload: dict,
    fetched_at: datetime,
    ttl_expires_at: Optional[datetime] = None,
    owner_project_id: Optional[int] = None,
    license_enforced: bool = True,
    cost_units: int = 0,
    cost_cents: int = 0,
) -> ExternalApiPayload:
    """01.2 convenience: compute canonical params and hash, then persist payload.
    Returns the created ExternalApiPayload row.
    """
    canon = canonical_params(provider, endpoint, params)
    ph = make_params_hash(canon)
    return store_external_api_payload(
        db,
        provider=provider,
        endpoint=endpoint,
        params_hash=ph,
        payload=payload,
        fetched_at=fetched_at,
        ttl_expires_at=ttl_expires_at,
        owner_project_id=owner_project_id,
        license_enforced=license_enforced,
        cost_units=cost_units,
        cost_cents=cost_cents,
    )


def read_json_from_uri(uri: str) -> dict:
    """Read JSON content back from a stored URI with path hardening.
    Allowed schemes/locations:
    - gs://bucket/key via ad-hoc GCSStorage
    - file://<abs_path> under settings.LOCAL_STORAGE_DIR
    - Absolute/relative filesystem path under settings.LOCAL_STORAGE_DIR
    """
    # Allow Google Cloud Storage URIs
    if uri.startswith("gs://"):
        without_scheme = uri[5:]
        parts = without_scheme.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid GCS URI: {uri}")
        bucket, key = parts
        store = GCSStorage(bucket)
        return store.get_json(key)

    # Normalize and validate local paths against allowed base
    def _safe_local_read(path_like: str) -> dict:
        base = os.path.abspath(settings.LOCAL_STORAGE_DIR)
        candidate = os.path.abspath(path_like)
        # Ensure candidate is within allowed base directory
        try:
            common = os.path.commonpath([base, candidate])
        except Exception:
            raise ValueError("Invalid path")
        if common != base:
            raise PermissionError("URI outside allowed storage base")
        with open(candidate, "rb") as f:
            return json.loads(f.read().decode("utf-8"))

    if uri.startswith("file://"):
        return _safe_local_read(uri[7:])

    # Fallback: treat as filesystem path (absolute or relative) under allowed base
    if os.path.exists(uri):
        return _safe_local_read(uri)

    raise FileNotFoundError(f"Unsupported or missing URI: {uri}")


# ---------- Page assets (screenshots or similar) ----------

def store_page_asset(
    db: Session,
    *,
    project_id: int,
    page_id: int,
    asset_type: str,
    data: bytes,
    content_type: str = "image/png",
) -> PageAsset:
    """Persist a page asset (e.g., screenshot) to the project store and insert DB row."""
    store = get_storage_project()
    key, _ = key_screenshot(project_id, page_id, asset_type)

    checksum = hashlib.sha256(data).hexdigest()
    uri = store.put_bytes(key, data, content_type=content_type)

    # Sidecar metadata
    meta = {
        "project_id": project_id,
        "page_id": page_id,
        "asset_type": asset_type,
        "checksum_sha256": checksum,
        "content_type": content_type,
        "bytes": len(data),
    }
    store.put_json(sidecar_meta_key(key), meta)

    row = PageAsset(
        project_id=project_id,
        page_id=page_id,
        asset_type=asset_type,
        gcs_uri=uri,
        checksum_sha256=checksum,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# ---------- Facts (HTML snapshots) ----------

def store_page_facts_html(
    *,
    project_id: int,
    page_id: int,
    html_bytes: bytes,
    content_sha256: Optional[str] = None,
    meta: Optional[dict] = None,
) -> str:
    """Persist normalized HTML snapshot to the project facts store.

    Returns the URI to the stored facts object.
    """
    store = get_storage_project()
    checksum = content_sha256 or hashlib.sha256(html_bytes).hexdigest()
    key = key_facts_json(project_id, page_id, checksum)
    uri = store.put_json(key, {"html": html_bytes.decode("utf-8", errors="ignore")})
    side_meta = {
        "project_id": project_id,
        "page_id": page_id,
        "checksum_sha256": checksum,
        "content_type": "text/html; charset=utf-8",
        "bytes": len(html_bytes),
    }
    if isinstance(meta, dict):
        side_meta.update(meta)
    store.put_json(sidecar_meta_key(key), side_meta)
    try:
        FACTS_WRITES.labels(type="html").inc()
    except Exception:
        pass
    return uri


# ---------- Facts (Generic JSON) ----------

def store_page_facts_json(
    *,
    project_id: int,
    page_id: int,
    data: dict,
    content_sha256: Optional[str] = None,
    meta: Optional[dict] = None,
) -> str:
    """Persist compact JSON facts under facts/{project_id}/{page_id}/{checksum}.json.
    Returns the URI.
    """
    store = get_storage_project()
    data_bytes = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    checksum = content_sha256 or hashlib.sha256(data_bytes).hexdigest()
    key = key_facts_json(project_id, page_id, checksum)
    uri = store.put_json(key, data)
    side_meta = {
        "project_id": project_id,
        "page_id": page_id,
        "checksum_sha256": checksum,
        "content_type": "application/json",
        "bytes": len(data_bytes),
    }
    if isinstance(meta, dict):
        side_meta.update(meta)
    store.put_json(sidecar_meta_key(key), side_meta)
    try:
        FACTS_WRITES.labels(type="json").inc()
    except Exception:
        pass
    return uri

# ---------- Scan Result manifest wiring ----------

def write_scan_manifest_and_update(db: Session, scan: ScanResult, manifest: dict) -> ScanResult:
    """Write a manifest JSON for a scan result and update its evidence_manifest_uri."""
    store = get_storage_project()
    page_id = scan.page_id if scan.page_id is not None else 0
    key = key_manifest(scan.project_id, scan.scan_id, page_id)
    # Serialize once to compute metadata
    data_bytes = json.dumps(manifest, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    checksum = hashlib.sha256(data_bytes).hexdigest()
    uri = store.put_json(key, manifest)

    # Sidecar metadata for manifest (no signed URLs here; see 01.5 service)
    meta = {
        "project_id": scan.project_id,
        "scan_id": scan.scan_id,
        "page_id": page_id,
        "checksum_sha256": checksum,
        "content_type": "application/json",
        "bytes": len(data_bytes),
    }
    store.put_json(sidecar_meta_key(key), meta)

    scan.evidence_manifest_uri = uri
    db.commit()
    db.refresh(scan)
    return scan


# ---------- TTL helpers & cache decisions (01.3) ----------

def ttl_response_headers(ttl_expires_at: Optional[datetime], *, source: str, now: Optional[datetime] = None) -> dict:
    """Standard TTL headers for UI freshness badges per 01.3 spec.
    source: 'cache' | 'cache-stale' | 'provider'
    """
    headers = {"x-cache-source": source}
    if ttl_expires_at is not None:
        headers["x-ttl-expires-at"] = iso_utc(ttl_expires_at)
        n = now or now_utc()
        headers["x-ttl-remaining-seconds"] = str(remaining_ttl_seconds(ttl_expires_at, now=n))
    return headers


def latest_payload_by_hash(
    db: Session,
    *,
    provider: str,
    endpoint: str,
    params_hash: str,
):
    """Return the latest ExternalApiPayload row for a hash (or None)."""
    return (
        db.query(ExternalApiPayload)
        .filter(
            ExternalApiPayload.provider == provider,
            ExternalApiPayload.endpoint == endpoint,
            ExternalApiPayload.params_hash == params_hash,
        )
        .order_by(ExternalApiPayload.fetched_at.desc())
        .first()
    )


def cached_payload_decision(
    db: Session,
    *,
    provider: str,
    endpoint: str,
    params_hash: str,
    force_refresh: bool = False,
    stale_ok: bool = True,
    now: Optional[datetime] = None,
):
    """Decide cache hit/stale/miss and provide standard TTL headers.

    Returns a tuple: (row_or_none, source, headers)
    where source is one of: 'cache', 'cache-stale', 'miss'
    """
    row = latest_payload_by_hash(
        db, provider=provider, endpoint=endpoint, params_hash=params_hash
    )
    n = now or now_utc()
    if row is None:
        return None, "miss", {"x-cache-source": "miss"}
    
    # Update cache age metrics
    try:
        cache_age_seconds = (n - row.fetched_at).total_seconds()
        CACHE_AGE_SECONDS.labels(provider=provider, endpoint=endpoint).set(cache_age_seconds)
    except Exception:
        pass
    
    fresh = is_fresh(row.ttl_expires_at, now=n)
    if force_refresh:
        # Caller should bypass even if fresh; expose stale/fresh in headers for UI
        src = "cache" if fresh else "cache-stale"
        return row, src, ttl_response_headers(row.ttl_expires_at, source=src, now=n)
    # Not forcing; respect stale_ok policy.
    if fresh or stale_ok:
        return (
            row,
            "cache" if fresh else "cache-stale",
            ttl_response_headers(row.ttl_expires_at, source=("cache" if fresh else "cache-stale"), now=n),
        )
    # Stale and not allowed -> treat as miss to force provider fetch
    return None, "miss", {"x-cache-source": "miss"}


# ---------- Orchestrator: 01.2 + 01.3 + 01.4 in one helper ----------

def get_or_fetch_external_api_payload(
    db: Session,
    *,
    provider: str,
    endpoint: str,
    params: dict,
    fetcher: Callable[[], dict],
    force_refresh: bool = False,
    stale_ok: bool = True,
    singleflight_ttl_sec: int = 30,
) -> Tuple[ExternalApiPayload, dict]:
    """Return the latest payload row for canonical(params), fetching and persisting if needed.

    - Canonicalizes params and computes `params_hash` (01.2).
    - Decides cache reuse based on TTL (01.3).
    - Serializes provider fetches via distributed single-flight with Redis, with safe fallback (01.4).

    Returns (row, headers) where headers include standard TTL metadata for UI badges.
    """
    # 1) Canonical params and hash
    canon = canonical_params(provider, endpoint, params)
    ph = make_params_hash(canon)

    # 2) Quick cache decision (double-checked later inside the lock when fetching)
    row, source, headers = cached_payload_decision(
        db, provider=provider, endpoint=endpoint, params_hash=ph, force_refresh=force_refresh, stale_ok=stale_ok
    )
    if row is not None and not force_refresh:
        try:
            CACHE_SRC.labels(provider=provider, endpoint=endpoint, source=headers.get("x-cache-source", "cache")).inc()
        except Exception:
            pass
        return row, headers

    # 3) Need to fetch (miss or forced). Coordinate with single-flight lock.
    lock_key = f"{provider}:{endpoint}:{ph}"
    # In dev/test, avoid long waits on Redis locks by using a small wait timeout.
    dev_wait = 5 if settings.DEV_MODE else None
    with single_flight_auto(lock_key, ttl_sec=singleflight_ttl_sec, wait_timeout_sec=dev_wait):
        # Re-check after acquiring lock (another worker may have populated it)
        row2 = latest_payload_by_hash(db, provider=provider, endpoint=endpoint, params_hash=ph)
        if row2 is not None and not force_refresh:
            n = now_utc()
            fresh = is_fresh(row2.ttl_expires_at, now=n)
            if fresh or stale_ok:
                headers2 = ttl_response_headers(row2.ttl_expires_at, source=("cache" if fresh else "cache-stale"), now=n)
                try:
                    CACHE_SRC.labels(provider=provider, endpoint=endpoint, source=headers2.get("x-cache-source", "cache")).inc()
                except Exception:
                    pass
                return row2, headers2

        # Call provider via fetcher()
        payload = fetcher() or {}
        # Special case: fetcher indicates to reuse cached row (e.g., HTTP 304 Not Modified)
        if isinstance(payload, dict) and payload.get("_reuse_cached_row"):
            row3 = latest_payload_by_hash(db, provider=provider, endpoint=endpoint, params_hash=ph)
            n = now_utc()
            # Use a distinct cache-source to track conditional reuse
            src = payload.get("reuse_source") or "provider-not-modified"
            headers3 = ttl_response_headers(row3.ttl_expires_at if row3 else None, source=src, now=n)
            try:
                CACHE_SRC.labels(provider=provider, endpoint=endpoint, source=src).inc()
            except Exception:
                pass
            # If no prior row exists, fall through to normal persist path
            if row3 is not None:
                return row3, headers3
        fetched_at = now_utc()
        persisted = store_external_api_payload(
            db,
            provider=provider,
            endpoint=endpoint,
            params_hash=ph,
            payload=payload,
            fetched_at=fetched_at,
        )
        # Headers for provider source
        headers3 = ttl_response_headers(persisted.ttl_expires_at, source="provider", now=fetched_at)
        try:
            CACHE_SRC.labels(provider=provider, endpoint=endpoint, source="provider").inc()
        except Exception:
            pass
        return persisted, headers3




