"""
Data Banks Service

Multi-tier storage management with cost optimization, TTL policies,
and automated lifecycle management for scan artifacts and project data.
"""
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime, timedelta
import asyncio
import hashlib
import json
import os
from pathlib import Path

from app.models.data_banks import (
    DataBank, DataArtifact, DataManifest, StorageQuota, DataAccessLog,
    TierMigrationJob, StorageTier, DataBankType, CompressionType,
    AccessPattern, LicenseType
)
from app.core.config import settings
from app.core.logging import get_logger
from app.core.sse_manager import sse_manager, SSEEventType, PrivacyLevel

logger = get_logger(__name__)


class StorageCostCalculator:
    """Calculates storage costs across different tiers."""
    
    # Cost per GB per month (USD)
    TIER_COSTS = {
        StorageTier.hot: 0.023,      # Similar to AWS S3 Standard
        StorageTier.warm: 0.0125,    # Similar to AWS S3 Standard-IA
        StorageTier.cold: 0.004,     # Similar to AWS S3 Glacier
        StorageTier.archive: 0.001   # Similar to AWS S3 Deep Archive
    }
    
    # Access costs per 1000 requests
    ACCESS_COSTS = {
        StorageTier.hot: 0.0004,
        StorageTier.warm: 0.001,
        StorageTier.cold: 0.01,
        StorageTier.archive: 0.05
    }
    
    def calculate_monthly_cost(self, size_bytes: int, tier: StorageTier, access_count: int = 0) -> float:
        """Calculate monthly storage cost."""
        size_gb = size_bytes / (1024 ** 3)
        storage_cost = size_gb * self.TIER_COSTS[tier]
        access_cost = (access_count / 1000) * self.ACCESS_COSTS[tier]
        return storage_cost + access_cost
    
    def recommend_tier(self, access_pattern: AccessPattern, size_bytes: int, age_days: int) -> StorageTier:
        """Recommend optimal storage tier based on usage patterns."""
        if access_pattern == AccessPattern.frequent or age_days < 30:
            return StorageTier.hot
        elif access_pattern == AccessPattern.regular or age_days < 90:
            return StorageTier.warm
        elif access_pattern == AccessPattern.occasional or age_days < 365:
            return StorageTier.cold
        else:
            return StorageTier.archive


class DataIntegrityManager:
    """Manages data integrity verification and checksums."""
    
    def calculate_checksum(self, data: bytes, algorithm: str = "sha256") -> str:
        """Calculate checksum for data."""
        if algorithm == "md5":
            return hashlib.md5(data).hexdigest()
        elif algorithm == "sha256":
            return hashlib.sha256(data).hexdigest()
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")
    
    def verify_artifact_integrity(self, artifact: DataArtifact, file_path: str) -> bool:
        """Verify artifact integrity against stored checksums."""
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            
            calculated_md5 = self.calculate_checksum(data, "md5")
            calculated_sha256 = self.calculate_checksum(data, "sha256")
            
            return (calculated_md5 == artifact.checksum_md5 and 
                   calculated_sha256 == artifact.checksum_sha256)
        except Exception as e:
            logger.error(f"Integrity verification failed for artifact {artifact.id}: {e}")
            return False
    
    def create_manifest_checksum(self, artifacts: List[DataArtifact]) -> str:
        """Create manifest checksum from artifact checksums."""
        combined_checksums = "".join(sorted([a.checksum_sha256 for a in artifacts]))
        return hashlib.sha256(combined_checksums.encode()).hexdigest()


class TTLManager:
    """Manages time-to-live policies and automatic cleanup."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_expired_data_banks(self) -> List[DataBank]:
        """Get data banks that have expired."""
        now = datetime.utcnow()
        return self.db.query(DataBank).filter(
            and_(
                DataBank.expires_at.isnot(None),
                DataBank.expires_at <= now,
                DataBank.is_active == True
            )
        ).all()
    
    def get_cleanup_candidates(self) -> List[DataBank]:
        """Get data banks eligible for cleanup based on TTL and access patterns."""
        now = datetime.utcnow()
        candidates = []
        
        # Banks with TTL that should be cleaned up
        ttl_candidates = self.db.query(DataBank).filter(
            and_(
                DataBank.ttl_days.isnot(None),
                DataBank.auto_cleanup == True,
                DataBank.is_active == True,
                func.date_part('day', now - DataBank.created_at) > DataBank.ttl_days
            )
        ).all()
        candidates.extend(ttl_candidates)
        
        # Banks not accessed for a long time
        stale_threshold = now - timedelta(days=180)
        stale_candidates = self.db.query(DataBank).filter(
            and_(
                DataBank.last_accessed_at < stale_threshold,
                DataBank.auto_cleanup == True,
                DataBank.is_active == True,
                DataBank.access_pattern == AccessPattern.rare
            )
        ).all()
        candidates.extend(stale_candidates)
        
        return list(set(candidates))  # Remove duplicates
    
    def calculate_expiry_date(self, bank: DataBank) -> Optional[datetime]:
        """Calculate expiry date for a data bank."""
        if not bank.ttl_days:
            return None
        return bank.created_at + timedelta(days=bank.ttl_days)


class DataBanksService:
    """Comprehensive data banks management service."""
    
    def __init__(self, db: Session):
        self.db = db
        self.cost_calculator = StorageCostCalculator()
        self.integrity_manager = DataIntegrityManager()
        self.ttl_manager = TTLManager(db)
        self.storage_root = Path(settings.STORAGE_ROOT if hasattr(settings, 'STORAGE_ROOT') else './local_storage')
    
    # Data Bank Management
    
    def create_data_bank(
        self,
        name: str,
        bank_type: DataBankType,
        project_id: Optional[int] = None,
        user_id: int = None,
        storage_tier: StorageTier = StorageTier.warm,
        ttl_days: Optional[int] = None,
        max_size_bytes: int = 1073741824,  # 1GB
        **kwargs
    ) -> DataBank:
        """Create a new data bank."""
        
        # Check quota
        if project_id:
            quota = self.get_project_quota(project_id)
            if quota and quota.current_data_banks >= (quota.max_data_banks or float('inf')):
                raise ValueError("Project data bank quota exceeded")
        
        # Calculate expiry date
        expires_at = None
        if ttl_days:
            expires_at = datetime.utcnow() + timedelta(days=ttl_days)
        
        bank = DataBank(
            name=name,
            bank_type=bank_type,
            project_id=project_id,
            created_by_id=user_id,
            storage_tier=storage_tier,
            ttl_days=ttl_days,
            max_size_bytes=max_size_bytes,
            expires_at=expires_at,
            **kwargs
        )
        
        self.db.add(bank)
        self.db.commit()
        self.db.refresh(bank)
        
        # Create storage directory
        bank_path = self.storage_root / "data_banks" / bank.bank_id
        bank_path.mkdir(parents=True, exist_ok=True)
        
        # Update quota
        if project_id:
            self.update_quota_usage(project_id=project_id)
        
        logger.info(f"Created data bank {bank.bank_id} for project {project_id}")
        return bank
    
    def store_artifact(
        self,
        data_bank_id: int,
        name: str,
        data: bytes,
        artifact_type: str,
        metadata: Dict[str, Any] = None,
        source_url: str = None,
        scan_id: str = None,
        compression: CompressionType = CompressionType.none
    ) -> DataArtifact:
        """Store an artifact in a data bank."""
        
        bank = self.db.query(DataBank).filter(DataBank.id == data_bank_id).first()
        if not bank:
            raise ValueError("Data bank not found")
        
        if bank.is_readonly:
            raise ValueError("Data bank is read-only")
        
        # Check size limits
        if bank.current_size_bytes + len(data) > bank.max_size_bytes:
            raise ValueError("Data bank size limit exceeded")
        
        # Calculate checksums
        md5_checksum = self.integrity_manager.calculate_checksum(data, "md5")
        sha256_checksum = self.integrity_manager.calculate_checksum(data, "sha256")
        
        # Store file
        bank_path = self.storage_root / "data_banks" / bank.bank_id
        file_path = bank_path / f"{md5_checksum}_{name}"
        
        # Apply compression if specified
        stored_data = data
        compressed_size = None
        if compression != CompressionType.none:
            stored_data = self._compress_data(data, compression)
            compressed_size = len(stored_data)
        
        with open(file_path, 'wb') as f:
            f.write(stored_data)
        
        # Create artifact record
        artifact = DataArtifact(
            data_bank_id=data_bank_id,
            name=name,
            artifact_type=artifact_type,
            file_path=str(file_path.relative_to(self.storage_root)),
            file_size_bytes=len(data),
            compression_type=compression,
            compressed_size_bytes=compressed_size,
            checksum_md5=md5_checksum,
            checksum_sha256=sha256_checksum,
            source_url=source_url,
            scan_id=scan_id,
            metadata=metadata or {}
        )
        
        self.db.add(artifact)
        
        # Update bank size
        bank.current_size_bytes += len(stored_data)
        bank.estimated_monthly_cost = self.cost_calculator.calculate_monthly_cost(
            bank.current_size_bytes, bank.storage_tier
        )
        
        self.db.commit()
        self.db.refresh(artifact)
        
        # Update quota
        if bank.project_id:
            self.update_quota_usage(project_id=bank.project_id)
        
        logger.info(f"Stored artifact {artifact.artifact_id} in bank {bank.bank_id}")
        return artifact
    
    def retrieve_artifact(self, artifact_id: int, user_id: int = None) -> Tuple[DataArtifact, bytes]:
        """Retrieve an artifact and its data."""
        
        artifact = self.db.query(DataArtifact).filter(DataArtifact.id == artifact_id).first()
        if not artifact:
            raise ValueError("Artifact not found")
        
        # Check access permissions
        bank = artifact.data_bank
        if bank.project_id and user_id:
            # Add project access check here if needed
            pass
        
        # Read file
        file_path = self.storage_root / artifact.file_path
        with open(file_path, 'rb') as f:
            stored_data = f.read()
        
        # Decompress if needed
        if artifact.compression_type != CompressionType.none:
            data = self._decompress_data(stored_data, artifact.compression_type)
        else:
            data = stored_data
        
        # Verify integrity
        if not self.integrity_manager.verify_artifact_integrity(artifact, str(file_path)):
            logger.warning(f"Integrity check failed for artifact {artifact_id}")
        
        # Update access tracking
        artifact.access_count += 1
        artifact.last_accessed_at = datetime.utcnow()
        bank.last_accessed_at = datetime.utcnow()
        
        # Log access
        self._log_access(
            artifact_id=artifact_id,
            data_bank_id=bank.id,
            access_type="read",
            user_id=user_id,
            project_id=bank.project_id,
            bytes_transferred=len(data)
        )
        
        self.db.commit()
        
        return artifact, data
    
    # Manifest Management
    
    def create_manifest(
        self,
        data_bank_id: int,
        name: str,
        artifact_ids: List[int],
        manifest_type: str = "scan_result",
        scan_id: str = None,
        project_id: int = None,
        user_id: int = None
    ) -> DataManifest:
        """Create a manifest for a collection of artifacts."""
        
        artifacts = self.db.query(DataArtifact).filter(
            DataArtifact.id.in_(artifact_ids)
        ).all()
        
        if len(artifacts) != len(artifact_ids):
            raise ValueError("Some artifacts not found")
        
        # Create manifest data
        manifest_data = {
            "artifacts": [
                {
                    "id": a.id,
                    "artifact_id": a.artifact_id,
                    "name": a.name,
                    "checksum_sha256": a.checksum_sha256,
                    "file_size_bytes": a.file_size_bytes
                }
                for a in artifacts
            ],
            "created_at": datetime.utcnow().isoformat(),
            "total_artifacts": len(artifacts),
            "total_size_bytes": sum(a.file_size_bytes for a in artifacts)
        }
        
        # Calculate manifest checksum
        manifest_checksum = self.integrity_manager.create_manifest_checksum(artifacts)
        
        manifest = DataManifest(
            data_bank_id=data_bank_id,
            name=name,
            manifest_type=manifest_type,
            scan_id=scan_id,
            project_id=project_id,
            created_by_id=user_id,
            artifact_count=len(artifacts),
            total_size_bytes=sum(a.file_size_bytes for a in artifacts),
            manifest_checksum=manifest_checksum,
            manifest_data=manifest_data
        )
        
        self.db.add(manifest)
        self.db.commit()
        self.db.refresh(manifest)
        
        logger.info(f"Created manifest {manifest.manifest_id} with {len(artifacts)} artifacts")
        return manifest
    
    def verify_manifest(self, manifest_id: int) -> bool:
        """Verify manifest integrity."""
        
        manifest = self.db.query(DataManifest).filter(DataManifest.id == manifest_id).first()
        if not manifest:
            raise ValueError("Manifest not found")
        
        # Get artifacts referenced in manifest
        artifact_ids = [a["id"] for a in manifest.manifest_data["artifacts"]]
        artifacts = self.db.query(DataArtifact).filter(
            DataArtifact.id.in_(artifact_ids)
        ).all()
        
        # Verify manifest checksum
        calculated_checksum = self.integrity_manager.create_manifest_checksum(artifacts)
        is_valid = calculated_checksum == manifest.manifest_checksum
        
        # Update verification status
        manifest.verification_status = "verified" if is_valid else "failed"
        manifest.last_verified_at = datetime.utcnow()
        self.db.commit()
        
        return is_valid
    
    # Quota Management
    
    def get_project_quota(self, project_id: int) -> Optional[StorageQuota]:
        """Get storage quota for a project."""
        return self.db.query(StorageQuota).filter(
            StorageQuota.project_id == project_id
        ).first()
    
    def update_quota_usage(self, project_id: int = None, user_id: int = None):
        """Update quota usage statistics."""
        
        if project_id:
            quota = self.get_project_quota(project_id)
            if not quota:
                return
            
            # Calculate current usage
            banks = self.db.query(DataBank).filter(DataBank.project_id == project_id).all()
            
            total_storage = sum(bank.current_size_bytes for bank in banks)
            total_artifacts = sum(len(bank.artifacts) for bank in banks)
            total_cost = sum(bank.estimated_monthly_cost for bank in banks)
            
            # Update by tier
            tier_usage = {}
            for tier in StorageTier:
                tier_banks = [b for b in banks if b.storage_tier == tier]
                tier_usage[f"{tier.value}_storage_bytes"] = sum(b.current_size_bytes for b in tier_banks)
            
            # Update quota
            quota.current_storage_bytes = total_storage
            quota.current_artifacts = total_artifacts
            quota.current_data_banks = len(banks)
            quota.current_monthly_cost = total_cost
            quota.last_calculated_at = datetime.utcnow()
            
            for field, value in tier_usage.items():
                setattr(quota, field, value)
            
            # Check limits
            quota.quota_exceeded = (
                total_storage > quota.max_storage_bytes or
                (quota.max_artifacts and total_artifacts > quota.max_artifacts) or
                (quota.max_data_banks and len(banks) > quota.max_data_banks)
            )
            
            quota.cost_exceeded = (
                quota.max_monthly_cost and total_cost > quota.max_monthly_cost
            )
            
            self.db.commit()
    
    # Tier Migration
    
    async def migrate_to_tier(
        self,
        data_bank_id: int,
        target_tier: StorageTier,
        reason: str = "manual",
        user_id: int = None
    ) -> TierMigrationJob:
        """Migrate a data bank to a different storage tier."""
        
        bank = self.db.query(DataBank).filter(DataBank.id == data_bank_id).first()
        if not bank:
            raise ValueError("Data bank not found")
        
        if bank.storage_tier == target_tier:
            raise ValueError("Bank is already in target tier")
        
        # Calculate cost savings
        current_cost = self.cost_calculator.calculate_monthly_cost(
            bank.current_size_bytes, bank.storage_tier
        )
        new_cost = self.cost_calculator.calculate_monthly_cost(
            bank.current_size_bytes, target_tier
        )
        estimated_savings = current_cost - new_cost
        
        # Create migration job
        job = TierMigrationJob(
            data_bank_id=data_bank_id,
            from_tier=bank.storage_tier,
            to_tier=target_tier,
            reason=reason,
            triggered_by_id=user_id,
            total_artifacts=len(bank.artifacts),
            total_bytes=bank.current_size_bytes,
            estimated_cost_savings=estimated_savings
        )
        
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        # Start migration in background
        asyncio.create_task(self._execute_migration(job.id))
        
        return job
    
    async def _execute_migration(self, job_id: int):
        """Execute tier migration job."""
        
        job = self.db.query(TierMigrationJob).filter(TierMigrationJob.id == job_id).first()
        if not job:
            return
        
        try:
            job.status = "running"
            job.started_at = datetime.utcnow()
            self.db.commit()
            
            bank = job.data_bank
            
            # Update bank tier
            old_tier = bank.storage_tier
            bank.storage_tier = job.to_tier
            bank.estimated_monthly_cost = self.cost_calculator.calculate_monthly_cost(
                bank.current_size_bytes, bank.storage_tier
            )
            
            # In a real implementation, this would involve actual data movement
            # For now, we'll simulate the process
            await asyncio.sleep(2)
            
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.progress_percentage = 100.0
            job.migrated_artifacts = job.total_artifacts
            job.migrated_bytes = job.total_bytes
            job.actual_cost_savings = job.estimated_cost_savings
            
            self.db.commit()
            
            # Publish SSE event
            await sse_manager.publish_event(
                project_id=bank.project_id,
                event_type=SSEEventType.SYSTEM_MAINTENANCE,
                data={
                    "type": "tier_migration",
                    "bank_id": bank.bank_id,
                    "from_tier": old_tier,
                    "to_tier": job.to_tier,
                    "cost_savings": job.actual_cost_savings
                },
                privacy_level=PrivacyLevel.INTERNAL
            )
            
            logger.info(f"Completed tier migration for bank {bank.bank_id}")
            
        except Exception as e:
            logger.error(f"Migration failed for job {job_id}: {e}")
            job.status = "failed"
            job.error_message = str(e)
            self.db.commit()
    
    # Cleanup and Maintenance
    
    async def cleanup_expired_banks(self) -> int:
        """Clean up expired data banks."""
        
        expired_banks = self.ttl_manager.get_expired_data_banks()
        cleaned_count = 0
        
        for bank in expired_banks:
            try:
                await self._cleanup_data_bank(bank)
                cleaned_count += 1
            except Exception as e:
                logger.error(f"Failed to cleanup bank {bank.bank_id}: {e}")
        
        return cleaned_count
    
    async def _cleanup_data_bank(self, bank: DataBank):
        """Clean up a single data bank."""
        
        # Delete physical files
        bank_path = self.storage_root / "data_banks" / bank.bank_id
        if bank_path.exists():
            import shutil
            shutil.rmtree(bank_path)
        
        # Mark as inactive
        bank.is_active = False
        self.db.commit()
        
        # Update quota
        if bank.project_id:
            self.update_quota_usage(project_id=bank.project_id)
        
        logger.info(f"Cleaned up data bank {bank.bank_id}")
    
    def optimize_storage_costs(self, project_id: int = None) -> List[Dict[str, Any]]:
        """Analyze and recommend storage cost optimizations."""
        
        recommendations = []
        
        # Get banks to analyze
        query = self.db.query(DataBank).filter(DataBank.is_active == True)
        if project_id:
            query = query.filter(DataBank.project_id == project_id)
        
        banks = query.all()
        
        for bank in banks:
            age_days = (datetime.utcnow() - bank.created_at).days
            
            # Check if tier can be optimized
            recommended_tier = self.cost_calculator.recommend_tier(
                bank.access_pattern, bank.current_size_bytes, age_days
            )
            
            if recommended_tier != bank.storage_tier:
                current_cost = self.cost_calculator.calculate_monthly_cost(
                    bank.current_size_bytes, bank.storage_tier
                )
                new_cost = self.cost_calculator.calculate_monthly_cost(
                    bank.current_size_bytes, recommended_tier
                )
                savings = current_cost - new_cost
                
                if savings > 0:
                    recommendations.append({
                        "bank_id": bank.bank_id,
                        "bank_name": bank.name,
                        "current_tier": bank.storage_tier,
                        "recommended_tier": recommended_tier,
                        "monthly_savings": round(savings, 4),
                        "reason": f"Access pattern: {bank.access_pattern}, Age: {age_days} days"
                    })
        
        return recommendations
    
    # Utility methods
    
    def _compress_data(self, data: bytes, compression: CompressionType) -> bytes:
        """Compress data using specified algorithm."""
        if compression == CompressionType.gzip:
            import gzip
            return gzip.compress(data)
        elif compression == CompressionType.lz4:
            try:
                import lz4.frame
                return lz4.frame.compress(data)
            except ImportError:
                logger.warning("lz4 not available, using gzip")
                import gzip
                return gzip.compress(data)
        elif compression == CompressionType.zstd:
            try:
                import zstandard as zstd
                cctx = zstd.ZstdCompressor()
                return cctx.compress(data)
            except ImportError:
                logger.warning("zstd not available, using gzip")
                import gzip
                return gzip.compress(data)
        else:
            return data
    
    def _decompress_data(self, data: bytes, compression: CompressionType) -> bytes:
        """Decompress data using specified algorithm."""
        if compression == CompressionType.gzip:
            import gzip
            return gzip.decompress(data)
        elif compression == CompressionType.lz4:
            try:
                import lz4.frame
                return lz4.frame.decompress(data)
            except ImportError:
                import gzip
                return gzip.decompress(data)
        elif compression == CompressionType.zstd:
            try:
                import zstandard as zstd
                dctx = zstd.ZstdDecompressor()
                return dctx.decompress(data)
            except ImportError:
                import gzip
                return gzip.decompress(data)
        else:
            return data
    
    def _log_access(
        self,
        access_type: str,
        user_id: int = None,
        project_id: int = None,
        data_bank_id: int = None,
        artifact_id: int = None,
        bytes_transferred: int = 0,
        success: bool = True,
        error_message: str = None
    ):
        """Log data access for audit and optimization."""
        
        log_entry = DataAccessLog(
            data_bank_id=data_bank_id,
            artifact_id=artifact_id,
            access_type=access_type,
            user_id=user_id,
            project_id=project_id,
            bytes_transferred=bytes_transferred,
            success=success,
            error_message=error_message
        )
        
        self.db.add(log_entry)
        # Note: Commit is handled by caller to avoid transaction issues




