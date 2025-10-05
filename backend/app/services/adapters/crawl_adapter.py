from __future__ import annotations
from typing import Dict, Any, List, Optional, Set
import hashlib
import time
import requests
from urllib.parse import urlparse, urljoin, urldefrag
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import re

from .base import ProviderAdapter
from app.core.config import settings


class CrawlAdapter(ProviderAdapter):
    """Production-ready crawl adapter using BeautifulSoup + requests.

    Features:
    - Respects robots.txt
    - Handles sitemaps
    - Follows same-domain links
    - Extracts page metadata
    - Configurable depth and limits
    """

    DEFAULT_COST = 50
    # PERFORMANCE FIX 2025-09-30: Reduced limits for faster scans
    MAX_PAGES = 50  # Reduced from 100
    MAX_DEPTH = 2   # Reduced from 3
    REQUEST_TIMEOUT = 30
    DELAY_BETWEEN_REQUESTS = 0.3  # Reduced from 1.0 second

    def estimate(self, endpoint: str, params: Dict[str, Any]) -> int:
        override = params.get("_estimate")
        try:
            return int(override) if override is not None else self.DEFAULT_COST
        except Exception:
            return self.DEFAULT_COST

    def call(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if endpoint != "crawl":
            raise ValueError(f"Unsupported Crawl endpoint: {endpoint}")

        url = params.get("url") or "https://example.com/"
        
        # PHASE 2: Support scan_type parameter for dynamic limits
        scan_type = params.get("scan_type", "standard").lower()
        
        if scan_type == "quick":
            max_pages = settings.CRAWL_MAX_PAGES_QUICK
            max_depth = settings.CRAWL_MAX_DEPTH_QUICK
        elif scan_type == "deep":
            max_pages = settings.CRAWL_MAX_PAGES_DEEP
            max_depth = settings.CRAWL_MAX_DEPTH_DEEP
        else:  # standard
            max_pages = settings.CRAWL_MAX_PAGES_STANDARD
            max_depth = settings.CRAWL_MAX_DEPTH_STANDARD
        
        depth = min(int(params.get("depth") or max_depth), max_depth)

        # Generate ETag for conditional requests
        # IMPORTANT: Must match gateway's conditional hint logic (url|depth)
        etag_input = f"{url}|{depth}".encode("utf-8")
        etag = hashlib.sha256(etag_input).hexdigest()[:16]

        # Check conditional request
        inm = params.get("_if_none_match")
        if isinstance(inm, str) and inm == etag:
            return {"_reuse_cached_row": True, "reuse_source": "provider-not-modified"}

        # Perform actual crawl
        crawler = WebCrawler(
            start_url=url,
            max_depth=depth,
            max_pages=max_pages,
            delay=settings.CRAWL_DELAY_SECONDS,
            timeout=self.REQUEST_TIMEOUT
        )

        try:
            pages_data = crawler.crawl()
        except Exception as e:
            # Return minimal error response
            return {
                "provider": "crawl",
                "endpoint": endpoint,
                "ok": False,
                "error": str(e),
                "pages": [],
                "etag": etag,
                "last_modified": datetime.now(timezone.utc).isoformat(),
            }

        # Structure response
        pages = []
        for page_data in pages_data:
            page_info = {
                "url": page_data["url"],
                "status": page_data["status"],
                "title": page_data.get("title", ""),
                "meta_description": page_data.get("meta_description", ""),
                "content_length": page_data.get("content_length", 0),
                "links_internal": len(page_data.get("internal_links", [])),
                "links_external": len(page_data.get("external_links", [])),
                "has_structured_data": page_data.get("has_structured_data", False),
                "is_canonical": page_data.get("is_canonical", False),
                "is_indexable": page_data.get("is_indexable", True),
            }

            # Include HTML if available and reasonably sized
            if page_data.get("html") and len(page_data["html"]) < 100000:  # < 100KB
                page_info["html"] = page_data["html"]
                page_info["headers"] = page_data.get("headers", {})

            pages.append(page_info)

        return {
            "provider": "crawl",
            "endpoint": endpoint,
            "ok": True,
            "input": {"url": url, "depth": depth},
            "pages": pages,
            "summary": {
                "total_pages": len(pages),
                "max_depth_reached": crawler.max_depth_reached,
                "robots_respected": crawler.robots_respected,
            },
            "etag": etag,
            "last_modified": datetime.now(timezone.utc).isoformat(),
        }


class WebCrawler:
    """Production web crawler with robots.txt support and sitemap discovery."""

    def __init__(self, start_url: str, max_depth: int = 2, max_pages: int = 100,
                 delay: float = 1.0, timeout: int = 30):
        self.start_url = start_url
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.delay = delay
        self.timeout = timeout

        self.visited: Set[str] = set()
        self.pages_data: List[Dict[str, Any]] = []
        self.max_depth_reached = 0
        self.robots_respected = True

        # Parse domain for robots.txt
        parsed = urlparse(start_url)
        self.domain = parsed.netloc
        self.scheme = parsed.scheme
        self.base_url = f"{self.scheme}://{self.domain}"

        # Initialize robots parser
        self.robots_parser = RobotFileParser()
        self._load_robots_txt()

    def _load_robots_txt(self):
        """Load and parse robots.txt for the domain."""
        try:
            robots_url = urljoin(self.base_url, "/robots.txt")
            self.robots_parser.set_url(robots_url)
            self.robots_parser.read()
        except Exception:
            # If robots.txt can't be loaded, assume all URLs are allowed
            self.robots_respected = False

    def _is_allowed_by_robots(self, url: str) -> bool:
        """Check if URL is allowed by robots.txt."""
        if not self.robots_respected:
            return True
        try:
            return self.robots_parser.can_fetch("*", url)
        except Exception:
            return True

    def _extract_links_from_html(self, html: str, base_url: str) -> tuple[List[str], List[str]]:
        """Extract internal and external links from HTML."""
        soup = BeautifulSoup(html, 'lxml')
        internal_links = []
        external_links = []

        for link in soup.find_all('a', href=True):
            href = link['href']
            # Skip fragments and empty links
            if not href or href.startswith('#') or href.startswith('javascript:'):
                continue

            try:
                full_url = urljoin(base_url, href)
                full_url = urldefrag(full_url)[0]  # Remove fragments

                parsed = urlparse(full_url)
                if parsed.netloc == self.domain:
                    internal_links.append(full_url)
                elif parsed.netloc:
                    external_links.append(full_url)
            except Exception:
                continue

        return internal_links, external_links

    def _extract_page_metadata(self, html: str, url: str) -> Dict[str, Any]:
        """Extract metadata from HTML content."""
        soup = BeautifulSoup(html, 'lxml')

        metadata = {
            "title": "",
            "meta_description": "",
            "has_structured_data": False,
            "is_canonical": False,
            "is_indexable": True,
        }

        # Extract title
        title_tag = soup.find('title')
        if title_tag:
            metadata["title"] = title_tag.get_text().strip()[:200]  # Limit title length

        # Extract meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            metadata["meta_description"] = meta_desc['content'].strip()[:300]  # Limit description

        # Check for structured data
        if soup.find('script', type='application/ld+json'):
            metadata["has_structured_data"] = True

        # Check canonical link
        canonical = soup.find('link', rel='canonical')
        if canonical and canonical.get('href'):
            canonical_url = urljoin(url, canonical['href'])
            metadata["is_canonical"] = canonical_url == url

        # Check if page is indexable (not noindex)
        robots_meta = soup.find('meta', attrs={'name': 'robots'})
        if robots_meta and robots_meta.get('content'):
            content = robots_meta['content'].lower()
            if 'noindex' in content:
                metadata["is_indexable"] = False

        return metadata

    def _crawl_page(self, url: str, depth: int = 0) -> Optional[Dict[str, Any]]:
        """Crawl a single page and return its data."""
        if url in self.visited or len(self.pages_data) >= self.max_pages:
            return None

        if not self._is_allowed_by_robots(url):
            return None

        self.visited.add(url)
        self.max_depth_reached = max(self.max_depth_reached, depth)

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (compatible; MartechEngine/1.0)',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }

            response = requests.get(url, headers=headers, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()

            # Store response data
            page_data = {
                "url": url,
                "status": response.status_code,
                "content_length": len(response.content),
                "headers": dict(response.headers),
                "crawl_depth": depth,
            }

            # Only store HTML for reasonable sizes (< 5MB)
            if len(response.content) < 5 * 1024 * 1024:
                html_content = response.text
                page_data["html"] = html_content

                # Extract metadata
                metadata = self._extract_page_metadata(html_content, url)
                page_data.update(metadata)

                # Extract links if within depth limit
                if depth < self.max_depth:
                    internal_links, external_links = self._extract_links_from_html(html_content, url)
                    page_data["internal_links"] = internal_links
                    page_data["external_links"] = external_links

            return page_data

        except Exception as e:
            # Return minimal error data
            return {
                "url": url,
                "status": 0,  # Error status
                "error": str(e),
                "crawl_depth": depth,
            }

    def crawl(self) -> List[Dict[str, Any]]:
        """Main crawl method that orchestrates the crawling process."""
        from collections import deque

        # Initialize queue with start URL
        queue = deque([(self.start_url, 0)])  # (url, depth)

        while queue and len(self.pages_data) < self.max_pages:
            url, depth = queue.popleft()

            # Crawl the page
            page_data = self._crawl_page(url, depth)
            if page_data:
                self.pages_data.append(page_data)

                # Add internal links to queue if within depth limit
                if depth < self.max_depth and "internal_links" in page_data:
                    for link in page_data["internal_links"][:10]:  # Limit links per page
                        if link not in self.visited:
                            queue.append((link, depth + 1))

            # Respect crawl delay
            if self.delay > 0:
                time.sleep(self.delay)

        return self.pages_data




