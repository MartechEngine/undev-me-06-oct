from __future__ import annotations

import time
from typing import Dict, Any, List, Optional, Protocol
from datetime import datetime, timezone
from urllib.parse import urlparse

from app.services.metrics import EXTRACTOR_RUNS, EXTRACTOR_ERRORS, EXTRACTOR_DURATION
import re


class ExtractContext:
    """Context for feature extraction."""

    def __init__(
        self,
        project_id: int,
        scan_id: str,
        store: Any,  # Would be the data store interface
        artifact_paths: Dict[str, str],
        extraction_time: Optional[datetime] = None
    ):
        self.project_id = project_id
        self.scan_id = scan_id
        self.store = store
        self.artifact_paths = artifact_paths
        self.extraction_time = extraction_time or datetime.now(timezone.utc)


class FeatureExtractor(Protocol):
    """Protocol for feature extractors."""

    def extract(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract features from context."""
        ...


class BaseFeatureExtractor:
    """Base class for feature extractors with common utilities."""

    def normalize_text(self, text: Optional[str]) -> str:
        """Normalize text: lowercase, trim."""
        if not text:
            return ""
        return text.lower().strip()

    def normalize_url(self, url: str) -> str:
        """Canonicalize URL."""
        if not url:
            return ""
        try:
            parsed = urlparse(url)
            # Simple canonicalization: lowercase scheme/host, remove www
            scheme = parsed.scheme.lower()
            netloc = parsed.netloc.lower()
            if netloc.startswith('www.'):
                netloc = netloc[4:]
            path = parsed.path
            return f"{scheme}://{netloc}{path}"
        except Exception:
            return url

    def safe_int(self, value: Any, default: int = 0) -> int:
        """Safely convert to int."""
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default

    def safe_float(self, value: Any, default: float = 0.0) -> float:
        """Safely convert to float."""
        try:
            return float(value)
        except (ValueError, TypeError):
            return default


class HTMLFeatureExtractor(BaseFeatureExtractor):
    """Extract features from HTML content."""

    @EXTRACTOR_DURATION.time()
    def extract(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract HTML features."""
        EXTRACTOR_RUNS.labels(extractor='html').inc()
        start_time = time.time()
        features = {}

        try:
            # Mock HTML reading - in real implementation, read from ctx.store
            html_path = ctx.artifact_paths.get('html', '')
            if not html_path:
                return {}

            # Mock HTML content - replace with actual store.read()
            html_content = "<html><head><title>Test Page</title><meta name='description' content='Test description'></head><body></body></html>"

            # Extract title
            title_match = re.search(r'<title[^>]*>([^<]+)</title>', html_content, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else ""
            features['page.html.meta.title'] = self.normalize_text(title)
            features['page.html.meta.title_len'] = len(title)

            # Extract meta description
            desc_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\'][^>]*>', html_content, re.IGNORECASE)
            desc = desc_match.group(1).strip() if desc_match else ""
            features['page.html.meta.description'] = self.normalize_text(desc)
            features['page.html.meta.description_len'] = len(desc)

            # Extract structured data presence
            features['page.html.has_structured_data'] = bool(re.search(r'<script[^>]*type=["\']application/ld\+json["\']', html_content, re.IGNORECASE))

            # Extract heading counts
            h1_count = len(re.findall(r'<h1[^>]*>.*?</h1>', html_content, re.IGNORECASE))
            h2_count = len(re.findall(r'<h2[^>]*>.*?</h2>', html_content, re.IGNORECASE))
            features['page.html.headings.h1_count'] = h1_count
            features['page.html.headings.h2_count'] = h2_count

            # Extract link counts
            internal_links = len(re.findall(r'<a[^>]*href=["\'][^"\']*://[^"\']*["\']', html_content))
            external_links = len(re.findall(r'<a[^>]*href=["\'][^"\']*["\']', html_content)) - internal_links
            features['page.html.links.internal_count'] = internal_links
            features['page.html.links.external_count'] = external_links

        except Exception as e:
            EXTRACTOR_ERRORS.labels(extractor='html').inc()
            features['page.html.extraction_error'] = str(e)

        # Add extraction metadata
        features['page.html.extraction_duration_ms'] = (time.time() - start_time) * 1000

        return features


class PSIFeatureExtractor(BaseFeatureExtractor):
    """Extract features from PageSpeed Insights data."""

    @EXTRACTOR_DURATION.time()
    def extract(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract PSI features."""
        EXTRACTOR_RUNS.labels(extractor='psi').inc()
        start_time = time.time()
        features = {}

        try:
            # Mock PSI data reading
            psi_path = ctx.artifact_paths.get('psi', '')
            if not psi_path:
                return {}

            # Mock PSI payload
            psi_data = {
                "lighthouseResult": {
                    "categories": {
                        "performance": {"score": 0.85},
                        "accessibility": {"score": 0.92},
                        "best-practices": {"score": 0.88},
                        "seo": {"score": 0.95}
                    },
                    "audits": {
                        "first-contentful-paint": {"numericValue": 1200},
                        "largest-contentful-paint": {"numericValue": 2500},
                        "cumulative-layout-shift": {"numericValue": 0.05},
                        "max-potential-fid": {"numericValue": 80}
                    }
                }
            }

            # Extract category scores
            categories = psi_data.get("lighthouseResult", {}).get("categories", {})
            features['psi.performance.score'] = self.safe_float(categories.get("performance", {}).get("score", 0)) * 100
            features['psi.accessibility.score'] = self.safe_float(categories.get("accessibility", {}).get("score", 0)) * 100
            features['psi.best_practices.score'] = self.safe_float(categories.get("best-practices", {}).get("score", 0)) * 100
            features['psi.seo.score'] = self.safe_float(categories.get("seo", {}).get("score", 0)) * 100

            # Extract Core Web Vitals
            audits = psi_data.get("lighthouseResult", {}).get("audits", {})
            features['psi.cwv.fcp_ms'] = self.safe_float(audits.get("first-contentful-paint", {}).get("numericValue", 0))
            features['psi.cwv.lcp_ms'] = self.safe_float(audits.get("largest-contentful-paint", {}).get("numericValue", 0))
            features['psi.cwv.cls'] = self.safe_float(audits.get("cumulative-layout-shift", {}).get("numericValue", 0))
            features['psi.cwv.fid_ms'] = self.safe_float(audits.get("max-potential-fid", {}).get("numericValue", 0))

        except Exception as e:
            EXTRACTOR_ERRORS.labels(extractor='psi').inc()
            features['psi.extraction_error'] = str(e)

        features['psi.extraction_duration_ms'] = (time.time() - start_time) * 1000
        return features


class GSCFeatureExtractor(BaseFeatureExtractor):
    """Extract features from Google Search Console data."""

    @EXTRACTOR_DURATION.time()
    def extract(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract GSC features."""
        EXTRACTOR_RUNS.labels(extractor='gsc').inc()
        start_time = time.time()
        features = {}

        try:
            # Mock GSC data
            gsc_data = {
                "rows": [
                    {"keys": ["/page1"], "clicks": 100, "impressions": 1000, "ctr": 0.1, "position": 5.2},
                    {"keys": ["/page2"], "clicks": 50, "impressions": 800, "ctr": 0.0625, "position": 7.8}
                ]
            }

            rows = gsc_data.get("rows", [])
            total_clicks = sum(self.safe_int(row.get("clicks", 0)) for row in rows)
            total_impressions = sum(self.safe_int(row.get("impressions", 0)) for row in rows)
            avg_ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
            avg_position = sum(self.safe_float(row.get("position", 0)) for row in rows) / len(rows) if rows else 0

            features['gsc.total_clicks'] = total_clicks
            features['gsc.total_impressions'] = total_impressions
            features['gsc.avg_ctr_percent'] = avg_ctr
            features['gsc.avg_position'] = avg_position
            features['gsc.pages_count'] = len(rows)

        except Exception as e:
            EXTRACTOR_ERRORS.labels(extractor='gsc').inc()
            features['gsc.extraction_error'] = str(e)

        features['gsc.extraction_duration_ms'] = (time.time() - start_time) * 1000
        return features


class SERFeatureExtractor(BaseFeatureExtractor):
    """Extract features from SERP data."""

    @EXTRACTOR_DURATION.time()
    def extract(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract SERP features."""
        EXTRACTOR_RUNS.labels(extractor='serp').inc()
        start_time = time.time()
        features = {}

        try:
            # Mock SERP data
            serp_data = {
                "result": [
                    {
                        "organic": [
                            {"url": "https://example.com/page1", "position": 3, "title": "Page 1", "description": "Desc 1"},
                            {"url": "https://example.com/page2", "position": 12, "title": "Page 2", "description": "Desc 2"}
                        ]
                    }
                ]
            }

            organic_results = serp_data.get("result", [{}])[0].get("organic", [])
            positions = [self.safe_int(r.get("position", 0)) for r in organic_results if r.get("position", 0) > 0]
            avg_position = sum(positions) / len(positions) if positions else 0

            features['serp.avg_position'] = avg_position
            features['serp.results_count'] = len(organic_results)
            features['serp.positions_list'] = positions

        except Exception as e:
            EXTRACTOR_ERRORS.labels(extractor='serp').inc()
            features['serp.extraction_error'] = str(e)

        features['serp.extraction_duration_ms'] = (time.time() - start_time) * 1000
        return features


class FeatureExtractorsRegistry:
    """Registry of feature extractors."""

    def __init__(self):
        self._extractors: Dict[str, FeatureExtractor] = {}
        self._register_builtin_extractors()

    def _register_builtin_extractors(self):
        """Register built-in extractors."""
        self.register_extractor("html", HTMLFeatureExtractor())
        self.register_extractor("psi", PSIFeatureExtractor())
        self.register_extractor("gsc", GSCFeatureExtractor())
        self.register_extractor("serp", SERFeatureExtractor())

    def register_extractor(self, name: str, extractor: FeatureExtractor):
        """Register an extractor."""
        self._extractors[name] = extractor

    def get_extractor(self, name: str) -> FeatureExtractor:
        """Get extractor by name."""
        return self._extractors[name]

    def list_extractors(self) -> List[str]:
        """List available extractors."""
        return list(self._extractors.keys())

    def extract_all(self, ctx: ExtractContext) -> Dict[str, Any]:
        """Extract features from all registered extractors."""
        all_features = {}
        for name, extractor in self._extractors.items():
            try:
                features = extractor.extract(ctx)
                all_features.update(features)
            except Exception as e:
                all_features[f'{name}.extraction_error'] = str(e)
        return all_features


# Global instance
_extractors_registry = None

def get_feature_extractors_registry() -> FeatureExtractorsRegistry:
    """Get the global feature extractors registry."""
    global _extractors_registry
    if _extractors_registry is None:
        _extractors_registry = FeatureExtractorsRegistry()
    return _extractors_registry


def extract_features(ctx: ExtractContext) -> Dict[str, Any]:
    """Extract all features for a given context."""
    registry = get_feature_extractors_registry()
    return registry.extract_all(ctx)




