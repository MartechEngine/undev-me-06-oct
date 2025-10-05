from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import uuid
import json
import logging
from pathlib import Path

from app.models.social import (
    CreativePreset, SocialAsset, ContentGenerationJob, SocialPost,
    SocialPlatform, ContentType, CreativePresetCategory, AssetType,
    ExportFormat, GenerationStatus
)
from app.schemas.social import (
    CreativePresetCreate, CreativePresetUpdate, SocialAssetCreate,
    ContentGenerationRequest, ContentGenerationResponse, AssetExportRequest,
    AssetExportResponse, AssetDownloadInfo
)
from app.core.sse_manager import SSEManager

logger = logging.getLogger(__name__)

class CreativeStudioService:
    """
    Creative Studio Service for AI-powered content generation and asset management.
    Based on sitemap.md requirements - NO social platform connections, only content 
    generation, download, and library functionality.
    """
    
    def __init__(self, db: Session, sse_manager: SSEManager):
        self.db = db
        self.sse_manager = sse_manager

    # Creative Preset Management
    def create_preset(self, project_id: int, preset_data: CreativePresetCreate) -> CreativePreset:
        """Create a new creative preset with brand guidelines and templates."""
        db_preset = CreativePreset(
            project_id=project_id,
            **preset_data.dict()
        )
        self.db.add(db_preset)
        self.db.commit()
        self.db.refresh(db_preset)
        
        logger.info(f"Created creative preset {db_preset.id} for project {project_id}")
        return db_preset

    def get_presets(self, project_id: int, category: Optional[CreativePresetCategory] = None) -> List[CreativePreset]:
        """Get creative presets for a project, optionally filtered by category."""
        query = self.db.query(CreativePreset).filter(
            CreativePreset.project_id == project_id,
            CreativePreset.is_active == True
        )
        
        if category:
            query = query.filter(CreativePreset.category == category)
            
        return query.order_by(CreativePreset.is_default.desc(), CreativePreset.usage_count.desc()).all()

    def update_preset(self, preset_id: int, project_id: int, preset_data: CreativePresetUpdate) -> Optional[CreativePreset]:
        """Update an existing creative preset."""
        db_preset = self.db.query(CreativePreset).filter(
            CreativePreset.id == preset_id,
            CreativePreset.project_id == project_id
        ).first()
        
        if not db_preset:
            return None
            
        for field, value in preset_data.dict(exclude_unset=True).items():
            setattr(db_preset, field, value)
            
        self.db.commit()
        self.db.refresh(db_preset)
        return db_preset

    # Content Generation
    async def generate_content(self, project_id: int, request: ContentGenerationRequest) -> ContentGenerationResponse:
        """Generate AI content based on request parameters."""
        # Create generation job
        job = ContentGenerationJob(
            project_id=project_id,
            post_id=request.post_id,
            creative_preset_id=request.creative_preset_id,
            job_type=request.job_type,
            prompt=request.prompt,
            parameters=request.parameters,
            estimated_credits=self._estimate_credits(request)
        )
        
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        # Start background generation task
        await self._start_generation_task(job, request)
        
        return ContentGenerationResponse(
            job_id=job.id,
            status=job.status,
            estimated_credits=job.estimated_credits
        )

    async def _start_generation_task(self, job: ContentGenerationJob, request: ContentGenerationRequest):
        """Start background content generation task."""
        try:
            # Update job status
            job.status = GenerationStatus.generating
            job.progress_percentage = 10
            self.db.commit()
            
            # Emit SSE event
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "CONTENT_GENERATION_STARTED",
                {
                    "job_id": job.id,
                    "job_type": job.job_type,
                    "status": job.status.value,
                    "progress": job.progress_percentage
                },
                privacy_level="internal"
            )
            
            # Simulate AI generation process
            generated_assets = []
            generated_content = {}
            
            if request.job_type == "text":
                generated_content = await self._generate_text_content(job, request)
            elif request.job_type == "image":
                generated_assets = await self._generate_image_assets(job, request)
            elif request.job_type == "video":
                generated_assets = await self._generate_video_assets(job, request)
            elif request.job_type == "carousel":
                generated_content, generated_assets = await self._generate_carousel_content(job, request)
            
            # Update job with results
            job.status = GenerationStatus.completed
            job.progress_percentage = 100
            job.generated_content = generated_content
            job.generated_assets = [asset.id for asset in generated_assets]
            job.completed_at = datetime.utcnow()
            job.actual_credits_used = job.estimated_credits  # Simplified
            
            self.db.commit()
            
            # Emit completion event
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "CONTENT_GENERATION_COMPLETED",
                {
                    "job_id": job.id,
                    "status": job.status.value,
                    "generated_assets": len(generated_assets),
                    "credits_used": job.actual_credits_used
                },
                privacy_level="internal"
            )
            
        except Exception as e:
            logger.error(f"Content generation failed for job {job.id}: {str(e)}")
            job.status = GenerationStatus.failed
            job.error_message = str(e)
            self.db.commit()
            
            await self.sse_manager.emit_event(
                f"project_{job.project_id}",
                "CONTENT_GENERATION_FAILED",
                {
                    "job_id": job.id,
                    "error": str(e)
                },
                privacy_level="internal"
            )

    async def _generate_text_content(self, job: ContentGenerationJob, request: ContentGenerationRequest) -> Dict[str, Any]:
        """Generate text content (captions, copy, etc.)."""
        # Simulate AI text generation
        job.progress_percentage = 50
        self.db.commit()
        
        # Get creative preset if specified
        preset = None
        if request.creative_preset_id:
            preset = self.db.query(CreativePreset).filter(
                CreativePreset.id == request.creative_preset_id
            ).first()
        
        # Simulate generated content based on platform and content type
        platform_copy = {
            "linkedin": f"Professional insight: {request.prompt}... #LinkedIn #Professional",
            "instagram": f"✨ {request.prompt} ✨\n\n#Instagram #Content #Creative",
            "twitter": f"{request.prompt} 🚀 #Twitter #Social",
            "facebook": f"Engaging post about {request.prompt}. What do you think? #Facebook"
        }
        
        generated_content = {
            "primary_copy": platform_copy.get(request.target_platform.value if request.target_platform else "linkedin"),
            "variations": [
                f"Variation 1: {request.prompt} - engaging version",
                f"Variation 2: {request.prompt} - professional version",
                f"Variation 3: {request.prompt} - casual version"
            ],
            "hashtags": ["#AI", "#Content", "#Marketing", "#Social"],
            "call_to_action": "Learn more in our latest blog post!",
            "brand_voice_compliance": True if preset else None
        }
        
        return generated_content

    async def _generate_image_assets(self, job: ContentGenerationJob, request: ContentGenerationRequest) -> List[SocialAsset]:
        """Generate image assets using AI."""
        job.progress_percentage = 30
        self.db.commit()
        
        # Get creative preset for brand guidelines
        preset = None
        if request.creative_preset_id:
            preset = self.db.query(CreativePreset).filter(
                CreativePreset.id == request.creative_preset_id
            ).first()
        
        # Simulate image generation for different formats
        assets = []
        formats = request.export_formats or [ExportFormat.original]
        
        for i, export_format in enumerate(formats):
            # Simulate file generation
            file_name = f"generated_image_{job.id}_{i}_{export_format.value}.jpg"
            file_path = f"/assets/generated/{job.project_id}/{file_name}"
            
            # Determine dimensions based on format
            dimensions = self._get_format_dimensions(export_format, preset)
            
            asset = SocialAsset(
                project_id=job.project_id,
                creative_preset_id=request.creative_preset_id,
                name=f"AI Generated Image - {export_format.value}",
                description=f"Generated from prompt: {request.prompt[:100]}...",
                asset_type=AssetType.image,
                file_path=file_path,
                file_size=1024 * 512,  # Simulated 512KB
                dimensions=dimensions,
                format="jpg",
                generation_prompt=request.prompt,
                generation_seed=str(uuid.uuid4()),
                model_version="imagen-2.0",
                generation_parameters=request.parameters,
                tags=["ai-generated", "social-media", export_format.value],
                available_formats=[export_format.value]
            )
            
            self.db.add(asset)
            assets.append(asset)
        
        job.progress_percentage = 80
        self.db.commit()
        self.db.refresh_all(assets)
        
        return assets

    async def _generate_video_assets(self, job: ContentGenerationJob, request: ContentGenerationRequest) -> List[SocialAsset]:
        """Generate video assets."""
        # Simplified video generation simulation
        job.progress_percentage = 60
        self.db.commit()
        
        file_name = f"generated_video_{job.id}.mp4"
        file_path = f"/assets/generated/{job.project_id}/{file_name}"
        
        asset = SocialAsset(
            project_id=job.project_id,
            creative_preset_id=request.creative_preset_id,
            name="AI Generated Video",
            description=f"Generated video from prompt: {request.prompt[:100]}...",
            asset_type=AssetType.video,
            file_path=file_path,
            file_size=1024 * 1024 * 5,  # Simulated 5MB
            dimensions={"width": 1080, "height": 1920},  # Vertical video
            duration=15.0,  # 15 seconds
            format="mp4",
            generation_prompt=request.prompt,
            generation_seed=str(uuid.uuid4()),
            model_version="video-gen-1.0",
            generation_parameters=request.parameters,
            tags=["ai-generated", "video", "social-media"]
        )
        
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        
        return [asset]

    async def _generate_carousel_content(self, job: ContentGenerationJob, request: ContentGenerationRequest) -> tuple[Dict[str, Any], List[SocialAsset]]:
        """Generate carousel content (multiple images + text)."""
        # Generate text content
        text_content = await self._generate_text_content(job, request)
        
        # Generate multiple images for carousel
        carousel_assets = []
        for i in range(3):  # Generate 3 carousel slides
            slide_request = ContentGenerationRequest(
                job_type="image",
                prompt=f"{request.prompt} - Slide {i+1}",
                parameters=request.parameters,
                creative_preset_id=request.creative_preset_id,
                target_platform=request.target_platform,
                export_formats=[ExportFormat.square_1x1]  # Carousel format
            )
            
            assets = await self._generate_image_assets(job, slide_request)
            carousel_assets.extend(assets)
        
        # Add carousel-specific content
        text_content["carousel_slides"] = [
            {"slide": i+1, "title": f"Slide {i+1} Title", "description": f"Slide {i+1} content"}
            for i in range(3)
        ]
        
        return text_content, carousel_assets

    # Asset Library Management
    def get_assets(self, project_id: int, asset_type: Optional[AssetType] = None, 
                  folder_path: Optional[str] = None, tags: Optional[List[str]] = None) -> List[SocialAsset]:
        """Get assets from the library with optional filtering."""
        query = self.db.query(SocialAsset).filter(SocialAsset.project_id == project_id)
        
        if asset_type:
            query = query.filter(SocialAsset.asset_type == asset_type)
        if folder_path:
            query = query.filter(SocialAsset.folder_path == folder_path)
        if tags:
            # Simple tag filtering - in production, use proper JSON queries
            for tag in tags:
                query = query.filter(SocialAsset.tags.contains([tag]))
        
        return query.order_by(SocialAsset.created_at.desc()).all()

    def create_asset_folder(self, project_id: int, folder_path: str, parent_path: Optional[str] = None) -> bool:
        """Create a virtual folder in the asset library."""
        # In a real implementation, this would create folder metadata
        # For now, we'll just validate the path structure
        if parent_path:
            full_path = f"{parent_path}/{folder_path}"
        else:
            full_path = folder_path
            
        logger.info(f"Created asset folder: {full_path} for project {project_id}")
        return True

    # Export and Download
    def export_assets(self, project_id: int, export_request: AssetExportRequest) -> AssetExportResponse:
        """Export assets for download."""
        assets = self.db.query(SocialAsset).filter(
            SocialAsset.project_id == project_id,
            SocialAsset.id.in_(export_request.asset_ids)
        ).all()
        
        if not assets:
            raise ValueError("No assets found for export")
        
        # Generate export ID and download URL
        export_id = str(uuid.uuid4())
        download_url = f"/api/v1/social/assets/download/{export_id}"
        expires_at = datetime.utcnow() + timedelta(hours=24)  # 24-hour expiry
        
        # Calculate total size
        total_size = sum(asset.file_size or 0 for asset in assets)
        
        # Update asset usage tracking
        for asset in assets:
            asset.usage_count += 1
            if export_request.export_format != ExportFormat.original:
                if not asset.available_formats:
                    asset.available_formats = []
                if export_request.export_format.value not in asset.available_formats:
                    asset.available_formats.append(export_request.export_format.value)
        
        self.db.commit()
        
        logger.info(f"Created export {export_id} for {len(assets)} assets from project {project_id}")
        
        return AssetExportResponse(
            export_id=export_id,
            download_url=download_url,
            expires_at=expires_at,
            file_count=len(assets),
            total_size_bytes=total_size
        )

    def get_asset_download_info(self, project_id: int, asset_id: int, 
                               export_format: ExportFormat = ExportFormat.original) -> Optional[AssetDownloadInfo]:
        """Get download information for a specific asset."""
        asset = self.db.query(SocialAsset).filter(
            SocialAsset.id == asset_id,
            SocialAsset.project_id == project_id
        ).first()
        
        if not asset:
            return None
        
        # Generate signed download URL (simplified)
        download_url = f"/api/v1/social/assets/{asset_id}/download?format={export_format.value}"
        expires_at = datetime.utcnow() + timedelta(hours=1)  # 1-hour expiry
        
        return AssetDownloadInfo(
            asset_id=asset.id,
            name=asset.name,
            file_path=asset.file_path,
            download_url=download_url,
            expires_at=expires_at,
            file_size=asset.file_size or 0,
            format=asset.format or "unknown"
        )

    # Brand Compliance
    def check_brand_compliance(self, project_id: int, asset_id: int) -> Dict[str, Any]:
        """Check if an asset complies with brand guidelines."""
        asset = self.db.query(SocialAsset).filter(
            SocialAsset.id == asset_id,
            SocialAsset.project_id == project_id
        ).first()
        
        if not asset or not asset.creative_preset_id:
            return {"compliant": True, "checks": [], "notes": "No brand guidelines to check"}
        
        preset = self.db.query(CreativePreset).filter(
            CreativePreset.id == asset.creative_preset_id
        ).first()
        
        if not preset:
            return {"compliant": True, "checks": [], "notes": "No preset found"}
        
        # Simulate brand compliance checks
        checks = []
        
        if preset.brand_colors:
            checks.append({"check": "color_palette", "passed": True, "note": "Colors match brand palette"})
        
        if preset.dimensions:
            checks.append({"check": "dimensions", "passed": True, "note": "Dimensions within safe zones"})
        
        if preset.logo_placement:
            checks.append({"check": "logo_placement", "passed": True, "note": "Logo properly positioned"})
        
        compliant = all(check["passed"] for check in checks)
        
        # Update asset compliance status
        asset.brand_compliant = compliant
        if not compliant:
            asset.compliance_notes = "Failed brand compliance checks"
        
        self.db.commit()
        
        return {
            "compliant": compliant,
            "checks": checks,
            "notes": asset.compliance_notes or "All checks passed"
        }

    # Utility Methods
    def _estimate_credits(self, request: ContentGenerationRequest) -> int:
        """Estimate credits required for content generation."""
        base_credits = {
            "text": 1,
            "image": 5,
            "video": 20,
            "carousel": 15
        }
        
        credits = base_credits.get(request.job_type, 5)
        
        # Add credits for multiple export formats
        if request.export_formats and len(request.export_formats) > 1:
            credits += len(request.export_formats) - 1
        
        return credits

    def _get_format_dimensions(self, export_format: ExportFormat, preset: Optional[CreativePreset] = None) -> Dict[str, int]:
        """Get dimensions for a specific export format."""
        format_dimensions = {
            ExportFormat.original: {"width": 1080, "height": 1080},
            ExportFormat.square_1x1: {"width": 1080, "height": 1080},
            ExportFormat.landscape_16x9: {"width": 1920, "height": 1080},
            ExportFormat.portrait_9x16: {"width": 1080, "height": 1920},
            ExportFormat.story_9x16: {"width": 1080, "height": 1920},
            ExportFormat.cover_16x9: {"width": 1200, "height": 675}
        }
        
        # Use preset dimensions if available
        if preset and preset.dimensions:
            return preset.dimensions
        
        return format_dimensions.get(export_format, {"width": 1080, "height": 1080})

    def get_generation_job_status(self, project_id: int, job_id: int) -> Optional[ContentGenerationJob]:
        """Get the status of a content generation job."""
        return self.db.query(ContentGenerationJob).filter(
            ContentGenerationJob.id == job_id,
            ContentGenerationJob.project_id == project_id
        ).first()




