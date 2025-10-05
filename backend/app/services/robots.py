from __future__ import annotations

import time
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import urllib.robotparser as robotparser
from typing import Optional

from redis import Redis

from app.core.config import settings

_USER_AGENT = "MartechEngineBot/1.0"
_CACHE_TTL_SEC = 3600  # 1h

_redis: Optional[Redis] = None


def _r() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def _robots_url(url: str) -> str:
    p = urlparse(url)
    scheme = p.scheme or "http"
    netloc = p.netloc
    return f"{scheme}://{netloc}/robots.txt"


def _fetch_robots_text(url: str) -> str:
    try:
        with urlopen(url, timeout=5) as resp:
            if resp.status >= 400:
                return ""
            data = resp.read()
            return data.decode("utf-8", errors="ignore")
    except (URLError, HTTPError, TimeoutError):
        return ""
    except Exception:
        return ""


def _get_robotparser(url: str) -> robotparser.RobotFileParser:
    key = f"robots:{urlparse(url).netloc}"
    r = _r()
    txt = r.get(key)
    if txt is None:
        txt = _fetch_robots_text(_robots_url(url))
        # Cache even empty content to avoid repeated fetches
        r.setex(key, _CACHE_TTL_SEC, txt)
    rp = robotparser.RobotFileParser()
    rp.parse(txt.splitlines())
    return rp


def is_allowed(url: str, user_agent: str = _USER_AGENT) -> bool:
    rp = _get_robotparser(url)
    try:
        return rp.can_fetch(user_agent, url)
    except Exception:
        return True


def list_sitemaps(url: str) -> list[str]:
    """Discover sitemap URLs from robots.txt. Cached in Redis for 1h.

    Note: stdlib robotparser does not expose sitemaps; we parse robots.txt lines.
    """
    p = urlparse(url)
    hostkey = p.netloc
    r = _r()
    cache_key = f"robots:{hostkey}:sitemaps"
    cached = r.get(cache_key)
    if cached is not None:
        try:
            return [s for s in cached.split("\n") if s]
        except Exception:
            pass
    txt = _fetch_robots_text(_robots_url(url))
    sitemaps: list[str] = []
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if line.lower().startswith('sitemap:'):
            val = line.split(':', 1)[1].strip()
            if val:
                sitemaps.append(val)
    try:
        r.setex(cache_key, _CACHE_TTL_SEC, "\n".join(sitemaps))
    except Exception:
        pass
    return sitemaps


def _fetch_text(url: str, timeout: float = 5.0) -> str:
    try:
        with urlopen(url, timeout=timeout) as resp:
            if getattr(resp, "status", 200) == 200:
                data = resp.read()
                try:
                    return data.decode("utf-8", errors="replace")
                except Exception:
                    return ""
    except Exception:
        pass
    return ""


def fetch_sitemap_urls(sitemap_url: str, limit: int = 200) -> list[str]:
    """Fetch a sitemap or sitemap index and return up to `limit` page URLs.

    - Supports <urlset><url><loc>...
    - Supports <sitemapindex><sitemap><loc>... (1 level of nesting)
    """
    xml_text = _fetch_text(sitemap_url)
    if not xml_text:
        return []
    urls: list[str] = []
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return []
    tag = root.tag.lower()
    # Strip namespace if present
    if tag.endswith('urlset') or tag.endswith('urlset}'):
        for u in root.findall('.//{*}url'):
            loc = u.find('{*}loc')
            if loc is not None and isinstance(loc.text, str) and loc.text.strip():
                urls.append(loc.text.strip())
                if len(urls) >= limit:
                    break
        return urls
    if tag.endswith('sitemapindex') or tag.endswith('sitemapindex}'):
        # Visit nested sitemaps (bounded)
        children = []
        for sm in root.findall('.//{*}sitemap'):
            loc = sm.find('{*}loc')
            if loc is not None and isinstance(loc.text, str) and loc.text.strip():
                children.append(loc.text.strip())
        for child in children[: min(10, len(children))]:
            if len(urls) >= limit:
                break
            inner = fetch_sitemap_urls(child, limit=(limit - len(urls)))
            for u in inner:
                urls.append(u)
                if len(urls) >= limit:
                    break
        return urls
    return []


def list_host_sitemap_urls(start_url: str, per_sitemap_limit: int = 100, overall_limit: int = 200) -> list[str]:
    """Discover sitemaps for a host and return a bounded list of page URLs for that host."""
    p = urlparse(start_url)
    host = p.netloc
    urls: list[str] = []
    for sm in list_sitemaps(start_url):
        if len(urls) >= overall_limit:
            break
        page_urls = fetch_sitemap_urls(sm, limit=per_sitemap_limit)
        for u in page_urls:
            try:
                up = urlparse(u)
                if up.netloc and up.netloc != host:
                    continue
                urls.append(u)
                if len(urls) >= overall_limit:
                    break
            except Exception:
                continue
    # Deduplicate preserving order
    seen = set()
    out = []
    for u in urls:
        if u in seen:
            continue
        seen.add(u)
        out.append(u)
    return out




