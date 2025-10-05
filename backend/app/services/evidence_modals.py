"""
Evidence Modals Service - Phase 5.2

Provides secure evidence access for issue detail modals with signed URLs
and artifact management per subphase 05.2 specifications.
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.services.signed_urls import generate_signed_url
from app.core.logging import get_logger
from app.models.scan_orchestration import ScanArtifact, ScanOrchestration

logger = get_logger(__name__)


class EvidenceModalsService:
    """
    Service for handling evidence modals with secure artifact access.
    Implements signed URL generation and evidence retrieval per Phase 5.2.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_issue_evidence(
        self,
        project_id: int,
        issue_id: str,
        evidence_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Get evidence data for an issue with signed URLs for secure access.
        
        Args:
            project_id: Project ID for authorization
            issue_id: Issue ID to get evidence for
            evidence_types: Optional list of evidence types to include
        
        Returns:
            Dictionary with evidence data and signed URLs
        """
        try:
            evidence_data = {
                "issue_id": issue_id,
                "evidence_sources": [],
                "artifacts": [],
                "screenshots": [],
                "raw_data": []
            }

            # Real artifacts from DB (created by aggregation step)
            db_artifacts = self._get_issue_artifacts(project_id=project_id, issue_id=issue_id)
            if db_artifacts:
                src_items: List[Dict[str, Any]] = []
                for a in db_artifacts:
                    signed_url = None
                    expires_at = None
                    try:
                        if a.storage_uri:
                            pair = generate_signed_url(uri=a.storage_uri, ttl_seconds=300)
                            if pair:
                                signed_url, expires_at = pair
                    except Exception:
                        signed_url, expires_at = None, None
                    src_items.append({
                        "id": a.artifact_key or a.artifact_name,
                        "type": a.artifact_type,
                        "title": a.artifact_name,
                        "size": f"{(a.file_size_bytes or 0)} bytes" if a.file_size_bytes else None,
                        "signed_url": signed_url,
                        "expires_at": expires_at,
                        "storage_uri": a.storage_uri,
                        "metadata": a.artifact_metadata or {},
                    })

                evidence_data["evidence_sources"].append({
                    "source_type": "generated",
                    "title": "Analyzer Evidence",
                    "description": "Artifacts generated from analyzer results",
                    "artifacts": src_items,
                    "freshness_state": "fresh",
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                })

            # Optional mock sources to maintain parity while backend integrations are developed
            if not evidence_types or "crawl" in evidence_types:
                crawl_evidence = self._get_crawl_evidence(project_id, issue_id)
                if crawl_evidence:
                    evidence_data["evidence_sources"].append(crawl_evidence)

            if not evidence_types or "psi" in evidence_types:
                psi_evidence = self._get_psi_evidence(project_id, issue_id)
                if psi_evidence:
                    evidence_data["evidence_sources"].append(psi_evidence)

            if not evidence_types or "gsc" in evidence_types:
                gsc_evidence = self._get_gsc_evidence(project_id, issue_id)
                if gsc_evidence:
                    evidence_data["evidence_sources"].append(gsc_evidence)

            if not evidence_types or "serp" in evidence_types:
                serp_evidence = self._get_serp_evidence(project_id, issue_id)
                if serp_evidence:
                    evidence_data["evidence_sources"].append(serp_evidence)

            return evidence_data

        except Exception as e:
            logger.error(f"Failed to get evidence for issue {issue_id}: {str(e)}")
            return {
                "issue_id": issue_id,
                "evidence_sources": [],
                "artifacts": [],
                "screenshots": [],
                "raw_data": [],
                "error": "Failed to retrieve evidence"
            }

    def _get_issue_artifacts(self, project_id: int, issue_id: str) -> List[ScanArtifact]:
        """Find artifacts for the latest orchestration in this project matching the issue.

        We match artifacts by artifact_key prefix 'issue:{issue_id}:' which is how the
        aggregation step persists them. We select from the most recent orchestration.
        """
        try:
            # Latest orchestration for the project
            orch = (
                self.db.query(ScanOrchestration)
                .filter(ScanOrchestration.project_id == project_id)
                .order_by(ScanOrchestration.queued_at.desc())
                .first()
            )
            if not orch:
                return []

            # Match artifacts by prefix on artifact_key to avoid JSON tag containment portability issues
            like_prefix = f"issue:{issue_id}:%"
            artifacts = (
                self.db.query(ScanArtifact)
                .filter(
                    and_(
                        ScanArtifact.orchestration_id == orch.id,
                        ScanArtifact.artifact_key.like(like_prefix),
                    )
                )
                .order_by(ScanArtifact.created_at.asc())
                .all()
            )
            return artifacts or []
        except Exception:
            return []
    
    def get_artifact_signed_url(
        self,
        project_id: int,
        artifact_id: str,
        ttl_seconds: int = 300
    ) -> Optional[tuple[str, str]]:
        """
        Generate a signed URL for secure artifact access.
        
        Args:
            project_id: Project ID for authorization
            artifact_id: Artifact ID to generate URL for
            ttl_seconds: TTL for the signed URL (max 300s per spec)
        
        Returns:
            Tuple (signed_url, expires_at_iso) or None if failed
        """
        try:
            # Enforce TTL limit per Phase 5.2 spec
            ttl_seconds = min(ttl_seconds, 300)
            
            # Mock artifact path - will be replaced with real artifact lookup
            mock_artifact_path = f"gs://martech-artifacts/projects/{project_id}/artifacts/{artifact_id}.json"
            
            signed_url, expires_at = generate_signed_url(
                uri=mock_artifact_path,
                ttl_seconds=ttl_seconds
            )
            
            logger.debug(f"Generated signed URL for artifact {artifact_id} with TTL {ttl_seconds}s")
            return signed_url, expires_at
            
        except Exception as e:
            logger.error(f"Failed to generate signed URL for artifact {artifact_id}: {str(e)}")
            return None
    
    def get_screenshot_signed_urls(
        self,
        project_id: int,
        page_id: int,
        form_factor: str = "desktop"
    ) -> List[Dict[str, Any]]:
        """
        Get signed URLs for PageSpeed screenshots with metadata.
        
        Args:
            project_id: Project ID for authorization
            page_id: Page ID to get screenshots for
            form_factor: "desktop" or "mobile"
        
        Returns:
            List of screenshot data with signed URLs
        """
        try:
            # Mock screenshot data - will be replaced with real PageSpeed screenshot retrieval
            screenshots = []
            
            screenshot_types = ["final-screenshot", "screenshot-thumbnails"]
            
            for screenshot_type in screenshot_types:
                mock_screenshot_path = f"gs://martech-screenshots/projects/{project_id}/pages/{page_id}/{form_factor}/{screenshot_type}.png"

                try:
                    signed_url, expires_at = generate_signed_url(
                        uri=mock_screenshot_path,
                        ttl_seconds=300
                    )
                except Exception:
                    signed_url, expires_at = None, None

                if signed_url and expires_at:
                    screenshots.append({
                        "type": screenshot_type,
                        "form_factor": form_factor,
                        "signed_url": signed_url,
                        "expires_at": expires_at,
                        "size": "1920x1080" if form_factor == "desktop" else "375x667"
                    })
            
            return screenshots
            
        except Exception as e:
            logger.error(f"Failed to get screenshot URLs for page {page_id}: {str(e)}")
            return []
    
    def _get_crawl_evidence(self, project_id: int, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get crawl evidence for an issue."""
        try:
            return {
                "source_type": "crawl",
                "title": "HTML Analysis",
                "description": "Raw HTML content and extracted metadata",
                "artifacts": [
                    {
                        "id": f"crawl_{issue_id}_html",
                        "type": "html_snapshot",
                        "title": "HTML Content",
                        "size": "45.2 KB",
                        **(lambda pair: {"signed_url": pair[0], "expires_at": pair[1]} if pair else {"signed_url": None, "expires_at": None})(
                            self.get_artifact_signed_url(project_id, f"crawl_{issue_id}_html")
                        )
                    },
                    {
                        "id": f"crawl_{issue_id}_metadata",
                        "type": "json",
                        "title": "Extracted Metadata",
                        "size": "2.1 KB",
                        **(lambda pair: {"signed_url": pair[0], "expires_at": pair[1]} if pair else {"signed_url": None, "expires_at": None})(
                            self.get_artifact_signed_url(project_id, f"crawl_{issue_id}_metadata")
                        )
                    }
                ],
                "freshness_state": "fresh",
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
        except Exception:
            return None
    
    def _get_psi_evidence(self, project_id: int, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get PageSpeed Insights evidence for an issue."""
        try:
            return {
                "source_type": "pagespeed",
                "title": "PageSpeed Insights",
                "description": "Core Web Vitals and performance metrics",
                "artifacts": [
                    {
                        "id": f"psi_{issue_id}_report",
                        "type": "json",
                        "title": "PSI Report",
                        "size": "12.8 KB",
                        **(lambda pair: {"signed_url": pair[0], "expires_at": pair[1]} if pair else {"signed_url": None, "expires_at": None})(
                            self.get_artifact_signed_url(project_id, f"psi_{issue_id}_report")
                        )
                    }
                ],
                "screenshots": self.get_screenshot_signed_urls(project_id, 1, "desktop"),
                "freshness_state": "fresh",
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
        except Exception:
            return None
    
    def _get_gsc_evidence(self, project_id: int, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get Google Search Console evidence for an issue."""
        try:
            return {
                "source_type": "gsc",
                "title": "Search Console Data",
                "description": "Search performance and indexing data",
                "artifacts": [
                    {
                        "id": f"gsc_{issue_id}_performance",
                        "type": "json",
                        "title": "Search Performance",
                        "size": "8.4 KB",
                        **(lambda pair: {"signed_url": pair[0], "expires_at": pair[1]} if pair else {"signed_url": None, "expires_at": None})(
                            self.get_artifact_signed_url(project_id, f"gsc_{issue_id}_performance")
                        )
                    }
                ],
                "freshness_state": "stale",
                "last_updated": (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
            }
        except Exception:
            return None
    
    def _get_serp_evidence(self, project_id: int, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get SERP evidence for an issue."""
        try:
            return {
                "source_type": "serp",
                "title": "SERP Analysis",
                "description": "Search engine results and competitor data",
                "artifacts": [
                    {
                        "id": f"serp_{issue_id}_results",
                        "type": "json",
                        "title": "SERP Results",
                        "size": "15.6 KB",
                        **(lambda pair: {"signed_url": pair[0], "expires_at": pair[1]} if pair else {"signed_url": None, "expires_at": None})(
                            self.get_artifact_signed_url(project_id, f"serp_{issue_id}_results")
                        )
                    }
                ],
                "freshness_state": "fresh",
                "last_updated": datetime.now(timezone.utc).isoformat()
            }
        except Exception:
            return None


def get_evidence_modals_service(db: Session) -> EvidenceModalsService:
    """Factory function to get EvidenceModalsService instance."""
    return EvidenceModalsService(db)




