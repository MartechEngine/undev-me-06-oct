"""
Cache freshness tracking service for DCS data quality monitoring.

Tracks data freshness states: Fresh, Stale, Degraded, Unavailable
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass
from sqlalchemy import desc

from sqlalchemy.orm import Session
from app.models.external_api_payload import ExternalApiPayload
from app.services.ttl_policy import is_fresh, remaining_ttl_seconds


class FreshnessState(Enum):
    """Data freshness states for cache tracking."""
    FRESH = "fresh"           # Data is within TTL and high quality
    STALE = "stale"          # Data is past TTL but still usable
    DEGRADED = "degraded"    # Data is significantly old or incomplete
    UNAVAILABLE = "unavailable"  # Data is missing or unusable


@dataclass
class FreshnessMetrics:
    """Freshness metrics for a data source."""
    state: FreshnessState
    age_seconds: int
    ttl_seconds: Optional[int]
    quality_score: float  # 0.0 to 1.0
    last_updated: datetime
    source_provider: str
    data_completeness: float  # 0.0 to 1.0


class FreshnessTracker:
    """Tracks and evaluates data freshness across all sources."""
    
    # Freshness thresholds (in seconds)
    STALE_THRESHOLD = 24 * 3600      # 24 hours
    DEGRADED_THRESHOLD = 7 * 24 * 3600  # 7 days
    
    def __init__(self, db: Session):
        self.db = db
    
    def evaluate_payload_freshness(
        self, 
        payload: ExternalApiPayload,
        current_time: Optional[datetime] = None
    ) -> FreshnessMetrics:
        """Evaluate freshness of an external API payload."""
        if current_time is None:
            current_time = datetime.now(timezone.utc)
            
        age_seconds = int((current_time - payload.fetched_at).total_seconds())
        
        # Determine TTL
        ttl_seconds = None
        if payload.ttl_expires_at:
            ttl_seconds = int((payload.ttl_expires_at - payload.fetched_at).total_seconds())
        
        # Calculate quality score based on payload completeness
        quality_score = self._calculate_quality_score(payload)
        
        # Calculate data completeness
        completeness = self._calculate_completeness(payload)
        
        # Determine freshness state
        state = self._determine_freshness_state(
            age_seconds, ttl_seconds, quality_score, completeness
        )
        
        return FreshnessMetrics(
            state=state,
            age_seconds=age_seconds,
            ttl_seconds=ttl_seconds,
            quality_score=quality_score,
            last_updated=payload.fetched_at,
            source_provider=payload.provider,
            data_completeness=completeness
        )
    
    def _determine_freshness_state(
        self, 
        age_seconds: int, 
        ttl_seconds: Optional[int],
        quality_score: float,
        completeness: float
    ) -> FreshnessState:
        """Determine freshness state based on age, TTL, and quality."""
        
        # Check if data is unavailable
        if quality_score < 0.1 or completeness < 0.1:
            return FreshnessState.UNAVAILABLE
        
        # Check TTL-based freshness
        if ttl_seconds and age_seconds <= ttl_seconds:
            # Within TTL - check quality
            if quality_score >= 0.8 and completeness >= 0.8:
                return FreshnessState.FRESH
            elif quality_score >= 0.5 and completeness >= 0.5:
                return FreshnessState.STALE
            else:
                return FreshnessState.DEGRADED
        
        # Past TTL or no TTL - use age thresholds
        if age_seconds <= self.STALE_THRESHOLD:
            if quality_score >= 0.7 and completeness >= 0.7:
                return FreshnessState.FRESH
            else:
                return FreshnessState.STALE
        elif age_seconds <= self.DEGRADED_THRESHOLD:
            if quality_score >= 0.4 and completeness >= 0.4:
                return FreshnessState.STALE
            else:
                return FreshnessState.DEGRADED
        else:
            return FreshnessState.DEGRADED
    
    def _calculate_quality_score(self, payload: ExternalApiPayload) -> float:
        """Calculate quality score based on payload characteristics."""
        try:
            # Parse payload to assess quality
            if not payload.payload_json:
                return 0.0
            
            data = payload.payload_json
            score = 0.0
            
            # Provider-specific quality checks
            if payload.provider == "psi":
                score = self._assess_psi_quality(data)
            elif payload.provider == "gsc":
                score = self._assess_gsc_quality(data)
            elif payload.provider == "crawl":
                score = self._assess_crawl_quality(data)
            elif payload.provider == "serp":
                score = self._assess_serp_quality(data)
            else:
                # Generic quality assessment
                score = self._assess_generic_quality(data)
            
            return max(0.0, min(1.0, score))
            
        except Exception:
            return 0.0
    
    def _assess_psi_quality(self, data: Dict[str, Any]) -> float:
        """Assess PageSpeed Insights data quality."""
        score = 0.0
        
        # Check for lighthouse results
        if "lighthouseResult" in data:
            lighthouse = data["lighthouseResult"]
            score += 0.4
            
            # Check for categories
            categories = lighthouse.get("categories", {})
            if categories:
                score += 0.3
                
                # Check for key metrics
                required_categories = ["performance", "accessibility", "best-practices", "seo"]
                present_categories = sum(1 for cat in required_categories if cat in categories)
                score += (present_categories / len(required_categories)) * 0.3
        
        # Check for loading experience data
        if "loadingExperience" in data:
            score += 0.1
            
        return score
    
    def _assess_gsc_quality(self, data: Dict[str, Any]) -> float:
        """Assess Google Search Console data quality."""
        score = 0.0
        
        if "rows" in data:
            rows = data["rows"]
            if rows:
                score += 0.5
                
                # Check data completeness
                complete_rows = sum(1 for row in rows if all(
                    key in row for key in ["clicks", "impressions", "ctr", "position"]
                ))
                if complete_rows > 0:
                    score += (complete_rows / len(rows)) * 0.5
        
        return score
    
    def _assess_crawl_quality(self, data: Dict[str, Any]) -> float:
        """Assess crawl data quality."""
        score = 0.0
        
        # Check for successful response
        if data.get("status_code", 0) < 400:
            score += 0.4
        
        # Check for content
        if data.get("content") or data.get("html"):
            score += 0.3
        
        # Check for metadata
        if data.get("title") or data.get("meta_description"):
            score += 0.2
        
        # Check for links
        if data.get("links") or data.get("internal_links"):
            score += 0.1
        
        return score
    
    def _assess_serp_quality(self, data: Dict[str, Any]) -> float:
        """Assess SERP data quality."""
        score = 0.0
        
        if "tasks" in data:
            tasks = data["tasks"]
            if tasks and len(tasks) > 0:
                task = tasks[0]
                if "result" in task:
                    results = task["result"]
                    if results and len(results) > 0:
                        score += 0.5
                        
                        # Check for organic results
                        organic = results[0].get("items", [])
                        if organic:
                            score += 0.5
        
        return score
    
    def _assess_generic_quality(self, data: Dict[str, Any]) -> float:
        """Generic data quality assessment."""
        if not data:
            return 0.0
        
        # Basic presence check
        score = 0.5
        
        # Check for nested data
        if any(isinstance(v, (dict, list)) for v in data.values()):
            score += 0.3
        
        # Check for reasonable data size
        if len(str(data)) > 100:
            score += 0.2
        
        return score
    
    def _calculate_completeness(self, payload: ExternalApiPayload) -> float:
        """Calculate data completeness score."""
        try:
            if not payload.payload_json:
                return 0.0
            
            # Provider-specific completeness checks
            if payload.provider == "psi":
                return self._psi_completeness(payload.payload_json)
            elif payload.provider == "gsc":
                return self._gsc_completeness(payload.payload_json)
            elif payload.provider == "crawl":
                return self._crawl_completeness(payload.payload_json)
            elif payload.provider == "serp":
                return self._serp_completeness(payload.payload_json)
            else:
                return 0.8  # Default for unknown providers
                
        except Exception:
            return 0.0
    
    def _psi_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate PSI data completeness."""
        completeness = 0.0
        
        if "lighthouseResult" in data:
            lighthouse = data["lighthouseResult"]
            completeness += 0.5
            
            # Check categories
            categories = lighthouse.get("categories", {})
            expected_categories = ["performance", "accessibility", "best-practices", "seo"]
            present = sum(1 for cat in expected_categories if cat in categories)
            completeness += (present / len(expected_categories)) * 0.3
            
            # Check audits
            if "audits" in lighthouse:
                completeness += 0.2
        
        return completeness
    
    def _gsc_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate GSC data completeness."""
        if "rows" not in data:
            return 0.0
        
        rows = data["rows"]
        if not rows:
            return 0.2  # Structure present but no data
        
        # Check for complete rows
        complete_rows = sum(1 for row in rows if all(
            key in row for key in ["clicks", "impressions", "ctr", "position"]
        ))
        
        return 0.3 + (complete_rows / len(rows)) * 0.7
    
    def _crawl_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate crawl data completeness."""
        completeness = 0.0
        
        # Basic response
        if data.get("status_code"):
            completeness += 0.3
        
        # Content
        if data.get("content") or data.get("html"):
            completeness += 0.4
        
        # Metadata
        metadata_fields = ["title", "meta_description", "canonical_url"]
        present_metadata = sum(1 for field in metadata_fields if data.get(field))
        completeness += (present_metadata / len(metadata_fields)) * 0.3
        
        return completeness
    
    def _serp_completeness(self, data: Dict[str, Any]) -> float:
        """Calculate SERP data completeness."""
        if "tasks" not in data:
            return 0.0
        
        tasks = data["tasks"]
        if not tasks:
            return 0.1
        
        task = tasks[0]
        if "result" not in task:
            return 0.2
        
        results = task["result"]
        if not results:
            return 0.3
        
        # Check for organic results
        organic = results[0].get("items", [])
        if not organic:
            return 0.5
        
        return 1.0

    def get_issue_freshness(self, project_id: int, issue_id: str) -> Dict[str, Any]:
        """Best-effort freshness for a specific issue.

        Notes:
        - We currently do not have a strict mapping from issue_id -> provider payloads.
        - For launch, we approximate by using the most recent ExternalApiPayload for the project.
        - This stabilizes callers like CostFreshnessChipsService without leaking provider details.
        """
        try:
            payload = (
                self.db.query(ExternalApiPayload)
                .filter(ExternalApiPayload.owner_project_id == project_id)
                .order_by(desc(ExternalApiPayload.fetched_at))
                .first()
            )

            if not payload:
                return {
                    "state": FreshnessState.UNAVAILABLE.value,
                    "ttl_seconds": 0,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "policy_name": "default",
                    "fallback_reason": "no_payloads",
                }

            metrics = self.evaluate_payload_freshness(payload)

            # Determine ttl_seconds from payload TTL window, fallback to 3600
            ttl_seconds: int = 3600
            if payload.ttl_expires_at:
                ttl_seconds = int((payload.ttl_expires_at - payload.fetched_at).total_seconds())

            return {
                "state": metrics.state.value,
                "ttl_seconds": max(0, ttl_seconds),
                "last_updated": payload.fetched_at.isoformat(),
                "policy_name": "default",
                "fallback_reason": None,
            }

        except Exception:
            return {
                "state": FreshnessState.UNAVAILABLE.value,
                "ttl_seconds": 0,
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "policy_name": "default",
                "fallback_reason": "error",
            }
    
    def get_project_freshness_summary(
        self, 
        project_id: int,
        scan_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get freshness summary for a project or scan."""
        
        # Query payloads for the project
        query = self.db.query(ExternalApiPayload).filter(
            ExternalApiPayload.owner_project_id == project_id
        )
        
        if scan_id:
            # Filter by scan-related envelope IDs when available in the model.
            # The testing SQLite model may not define envelope_id; in that case, skip this filter.
            if hasattr(ExternalApiPayload, "envelope_id"):
                query = query.filter(
                    ExternalApiPayload.envelope_id.like(f"scan:{scan_id}%")
                )
        
        payloads = query.all()
        
        if not payloads:
            return {
                "fresh_percent": 0,
                "stale_percent": 0,
                "degraded_percent": 0,
                "unavailable_percent": 100,
                "total_sources": 0,
                "by_provider": {}
            }
        
        # Evaluate freshness for each payload
        freshness_metrics = [
            self.evaluate_payload_freshness(payload) for payload in payloads
        ]
        
        # Calculate percentages
        total = len(freshness_metrics)
        fresh_count = sum(1 for m in freshness_metrics if m.state == FreshnessState.FRESH)
        stale_count = sum(1 for m in freshness_metrics if m.state == FreshnessState.STALE)
        degraded_count = sum(1 for m in freshness_metrics if m.state == FreshnessState.DEGRADED)
        unavailable_count = sum(1 for m in freshness_metrics if m.state == FreshnessState.UNAVAILABLE)
        
        # Group by provider
        by_provider = {}
        for metric in freshness_metrics:
            provider = metric.source_provider
            if provider not in by_provider:
                by_provider[provider] = {
                    "fresh": 0, "stale": 0, "degraded": 0, "unavailable": 0, "total": 0
                }
            by_provider[provider][metric.state.value] += 1
            by_provider[provider]["total"] += 1
        
        return {
            "fresh_percent": (fresh_count / total) * 100,
            "stale_percent": (stale_count / total) * 100,
            "degraded_percent": (degraded_count / total) * 100,
            "unavailable_percent": (unavailable_count / total) * 100,
            "total_sources": total,
            "by_provider": by_provider,
            "metrics": [
                {
                    "provider": m.source_provider,
                    "state": m.state.value,
                    "age_seconds": m.age_seconds,
                    "quality_score": m.quality_score,
                    "completeness": m.data_completeness
                }
                for m in freshness_metrics
            ]
        }


def get_freshness_tracker(db: Session) -> FreshnessTracker:
    """Get a freshness tracker instance."""
    return FreshnessTracker(db)




