from __future__ import annotations

from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

_STRIP_QUERY_PREFIXES = (
    "utm_",
    "gclid",
    "fbclid",
    "mc_eid",
    "mc_cid",
    "msclkid",
    "igshid",
)


def canonicalize(url: str) -> str:
    """Canonicalize URL per 02.2 guidelines (basic subset):
    - Lowercase scheme and host
    - Strip fragment
    - Sort query params; drop tracking params (utm_*, fbclid, gclid, msclkid, etc.)
    - Normalize default ports and multiple slashes
    """
    p = urlparse(url)
    scheme = (p.scheme or "http").lower()
    netloc = (p.netloc or "").lower()
    # Remove default ports
    if netloc.endswith(":80") and scheme == "http":
        netloc = netloc[:-3]
    if netloc.endswith(":443") and scheme == "https":
        netloc = netloc[:-4]
    # Normalize path: collapse multiple slashes
    path = "/" + "/".join(filter(None, p.path.split("/"))) if p.path else "/"
    # Clean query
    q = []
    for k, v in parse_qsl(p.query, keep_blank_values=True):
        lk = k.lower()
        if any(lk.startswith(pref) for pref in _STRIP_QUERY_PREFIXES):
            continue
        q.append((lk, v))
    q.sort()
    query = urlencode(q, doseq=True)
    # No fragment
    fragment = ""
    return urlunparse((scheme, netloc, path, "", query, fragment))




