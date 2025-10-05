"""
Creative Studio API Endpoints - Phase 6.1

API endpoints for AI-powered image generation using Imagen 2
for Social & Ads toolkit and AI Creative Studio functionality.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, get_owned_project
from app.models.user import User
from app.models.project import Project
from app.services.imagen_integration import ImagenIntegrationService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post("/creative/generate", response_model=Dict[str, Any])
async def generate_creative_image(
    prompt: str = Body(..., description="Text prompt for image generation"),
    style_options: Optional[Dict[str, Any]] = Body(None, description="Style parameters"),
    dimensions: Optional[Dict[str, int]] = Body(None, description="Image dimensions"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate creative image using Imagen 2 model.
    
    Core endpoint for Social & Ads toolkit and AI Creative Studio.
    Includes credit consumption logic and secure image storage.
    """
    try:
        service = ImagenIntegrationService(db)
        
        result = await service.generate_creative_image(
            project_id=project.id,
            user_id=current_user.id,
            prompt=prompt,
            style_options=style_options,
            dimensions=dimensions
        )
        
        return {
            "success": True,
            "data": result,
            "message": "Image generated successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating creative image: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/creative/generate/batch", response_model=Dict[str, Any])
async def generate_batch_images(
    prompts: List[str] = Body(..., description="List of text prompts"),
    style_options: Optional[Dict[str, Any]] = Body(None, description="Style parameters"),
    dimensions: Optional[Dict[str, int]] = Body(None, description="Image dimensions"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate multiple images in batch for efficiency.
    
    Optimized for bulk creative content generation with
    proper credit management and error handling.
    """
    try:
        if len(prompts) > 10:
            raise HTTPException(
                status_code=400,
                detail="Maximum 10 prompts allowed per batch"
            )
        
        service = ImagenIntegrationService(db)
        
        batch_result = await service.generate_batch_images(
            project_id=project.id,
            user_id=current_user.id,
            prompts=prompts,
            style_options=style_options,
            dimensions=dimensions
        )
        
        return {
            "success": True,
            "data": batch_result,
            "message": f"Batch generation completed: {len(batch_result['generated_images'])} successful, {len(batch_result['failed_generations'])} failed"
        }
        
    except Exception as e:
        logger.error(f"Error in batch image generation: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/creative/history", response_model=Dict[str, Any])
async def get_generation_history(
    limit: int = Query(20, ge=1, le=100, description="Number of items to return"),
    offset: int = Query(0, ge=0, description="Number of items to skip"),
    user_filter: Optional[int] = Query(None, description="Filter by user ID"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get history of generated images for a project.
    
    Provides paginated access to previously generated creative content
    with filtering and metadata for project management.
    """
    try:
        service = ImagenIntegrationService(db)
        
        history = await service.get_generation_history(
            project_id=project.id,
            user_id=user_filter,
            limit=limit,
            offset=offset
        )
        
        return {
            "success": True,
            "data": history,
            "message": f"Retrieved {len(history['items'])} generation history items"
        }
        
    except Exception as e:
        logger.error(f"Error getting generation history: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/creative/stats", response_model=Dict[str, Any])
async def get_generation_stats(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics about image generations for a project.
    
    Provides overview of creative content generation metrics,
    credit usage, and style preferences for dashboard display.
    """
    try:
        service = ImagenIntegrationService(db)
        
        stats = await service.get_generation_stats(project_id=project.id)
        
        return {
            "success": True,
            "data": stats,
            "message": "Generation statistics retrieved"
        }
        
    except Exception as e:
        logger.error(f"Error getting generation stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/creative/cost-calculator", response_model=Dict[str, Any])
async def calculate_generation_cost(
    width: int = Query(..., ge=256, le=2048, description="Image width"),
    height: int = Query(..., ge=256, le=2048, description="Image height"),
    style: str = Query("photorealistic", description="Image style"),
    quality: str = Query("standard", description="Image quality"),
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calculate credit cost for image generation parameters.
    
    Helps users understand pricing before generating images
    and plan their creative content budget effectively.
    """
    try:
        service = ImagenIntegrationService(db)
        
        dimensions = {"width": width, "height": height}
        style_options = {"style": style, "quality": quality}
        
        cost = service._calculate_generation_cost(dimensions, style_options)
        
        # Get current credit balance
        credit_service = service.credit_service
        balance_info = await credit_service.get_credit_balance(project_id=project.id)
        
        return {
            "success": True,
            "data": {
                "estimated_cost": cost,
                "dimensions": dimensions,
                "style_options": style_options,
                "current_balance": balance_info.get("balance", 0),
                "can_afford": balance_info.get("balance", 0) >= cost,
                "cost_breakdown": {
                    "base_cost": 10,
                    "size_multiplier": 1.0 if width * height <= 512 * 512 else 1.5,
                    "quality_multiplier": {"low": 0.8, "standard": 1.0, "high": 1.5, "ultra": 2.0}.get(quality, 1.0),
                    "style_multiplier": {"photorealistic": 1.0, "artistic": 1.2, "abstract": 1.1, "cartoon": 0.9}.get(style, 1.0)
                }
            },
            "message": f"Estimated cost: {cost} credits"
        }
        
    except Exception as e:
        logger.error(f"Error calculating generation cost: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/creative/styles", response_model=Dict[str, Any])
async def get_available_styles():
    """
    Get available image generation styles and their descriptions.
    
    Provides frontend with style options for user selection
    in creative content generation workflows.
    """
    try:
        styles = {
            "photorealistic": {
                "name": "Photorealistic",
                "description": "High-quality, realistic images that look like photographs",
                "use_cases": ["Product photography", "Portrait generation", "Realistic scenes"],
                "cost_multiplier": 1.0
            },
            "artistic": {
                "name": "Artistic",
                "description": "Creative, artistic interpretations with enhanced visual appeal",
                "use_cases": ["Marketing materials", "Social media content", "Brand imagery"],
                "cost_multiplier": 1.2
            },
            "abstract": {
                "name": "Abstract",
                "description": "Non-representational, conceptual artistic expressions",
                "use_cases": ["Background designs", "Creative concepts", "Artistic exploration"],
                "cost_multiplier": 1.1
            },
            "cartoon": {
                "name": "Cartoon",
                "description": "Stylized, cartoon-like illustrations",
                "use_cases": ["Character design", "Children's content", "Playful branding"],
                "cost_multiplier": 0.9
            }
        }
        
        quality_options = {
            "low": {"name": "Low", "description": "Basic quality, faster generation", "cost_multiplier": 0.8},
            "standard": {"name": "Standard", "description": "Good quality for most use cases", "cost_multiplier": 1.0},
            "high": {"name": "High", "description": "Premium quality for professional use", "cost_multiplier": 1.5},
            "ultra": {"name": "Ultra", "description": "Maximum quality for critical applications", "cost_multiplier": 2.0}
        }
        
        return {
            "success": True,
            "data": {
                "styles": styles,
                "quality_options": quality_options,
                "dimension_presets": {
                    "square_small": {"width": 512, "height": 512, "name": "Square Small"},
                    "square_large": {"width": 1024, "height": 1024, "name": "Square Large"},
                    "landscape": {"width": 1024, "height": 768, "name": "Landscape"},
                    "portrait": {"width": 768, "height": 1024, "name": "Portrait"},
                    "banner": {"width": 1200, "height": 400, "name": "Banner"}
                }
            },
            "message": "Available styles and options retrieved"
        }
        
    except Exception as e:
        logger.error(f"Error getting available styles: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")




