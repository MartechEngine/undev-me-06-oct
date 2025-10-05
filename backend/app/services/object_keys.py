from __future__ import annotations

from datetime import datetime, timezone
from typing import Tuple, Optional, Union
import re


_TS_FMT = "%Y%m%dT%H%M%SZ"


def _utc_ts(ts: Optional[datetime] = None) -> str:
    dt = ts or datetime.now(timezone.utc)
    return dt.strftime(_TS_FMT)


def _slug(s: str) -> str:
    # Keep simple, filesystem and GCS safe
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9._-]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "x"


def key_raw_json(provider: str, endpoint: str, params_hash: str, ts: Optional[datetime] = None) -> Tuple[str, str]:
    """
    raw/{provider}/{endpoint}/{params_hash}/{ts}.json
    Returns (key, ts_str)
    """
    ts_str = _utc_ts(ts)
    key = f"raw/{_slug(provider)}/{_slug(endpoint)}/{params_hash}/{ts_str}.json"
    return key, ts_str


def key_facts_json(project_id: Union[int, str], page_id: Union[int, str], checksum_sha256: str) -> str:
    """
    facts/{project_id}/{page_id}/{checksum}.json
    """
    return f"facts/{project_id}/{page_id}/{checksum_sha256}.json"


def key_screenshot(project_id: Union[int, str], page_id: Union[int, str], kind: str, ts: Optional[datetime] = None) -> Tuple[str, str]:
    """
    screenshots/{project_id}/{page_id}/{type}-{ts}.png
    Returns (key, ts_str)
    """
    ts_str = _utc_ts(ts)
    key = f"screenshots/{project_id}/{page_id}/{_slug(kind)}-{ts_str}.png"
    return key, ts_str


def key_manifest(project_id: Union[int, str], scan_id: Union[int, str], page_id: Union[int, str]) -> str:
    """
    manifests/{project_id}/{scan_id}/{page_id}.json
    """
    return f"manifests/{project_id}/{scan_id}/{page_id}.json"


def sidecar_meta_key(key: str) -> str:
    """Return sidecar metadata object key placed next to the object.
    *.meta.json next to the object as per 01.1 doc.
    """
    if key.endswith(".json"):
        return key[:-5] + ".meta.json"
    if key.endswith(".png"):
        return key[:-4] + ".meta.json"
    return key + ".meta.json"




