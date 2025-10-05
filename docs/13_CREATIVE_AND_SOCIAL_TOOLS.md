# Creative and Social Tools

## Overview
Complete creative and social tools implementation following the project structure and aligned with sitemap.md specifications for AI Creative Studio and social content generation (no account linking).

## 1. Backend Structure (backend/app/api/v1/routers/social_ads.py)

### 1.1 Social & Ads Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.creative_service import CreativeService
from app.services.social_planner_service import SocialPlannerService
from app.db.schemas.social import SocialPlanCreate, CreativeGenerationRequest

router = APIRouter(prefix="/social-ads", tags=["social-ads"])

@router.post("/projects/{project_id}/creative/generate")
async def generate_creative_asset(
    project_id: int,
    creative_request: CreativeGenerationRequest,
    current_user = Depends(get_current_user),
    creative_service: CreativeService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Calculate credit cost based on format and complexity
    credit_cost = creative_service.calculate_generation_cost(creative_request)
    
    # Reserve credits
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "creative_generation"
    )
    
    try:
        creative_asset = await creative_service.generate_creative(
            project_id, creative_request, reservation_id
        )
        return {"asset": creative_asset, "credits_used": credit_cost}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/social-planner")
async def get_social_calendar(
    project_id: int,
    month: Optional[str] = None,
    current_user = Depends(get_current_user),
    planner_service: SocialPlannerService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    calendar_data = await planner_service.get_social_calendar(project_id, month)
    return {"calendar": calendar_data}

@router.post("/projects/{project_id}/social-planner/campaigns")
async def create_social_campaign(
    project_id: int,
    campaign_data: SocialCampaignCreate,
    current_user = Depends(get_current_user),
    planner_service: SocialPlannerService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    campaign = await planner_service.create_campaign(project_id, campaign_data)
    return {"campaign": campaign}

@router.post("/campaigns/{campaign_id}/generate-assets")
async def bulk_generate_campaign_assets(
    campaign_id: int,
    generation_config: BulkGenerationConfig,
    current_user = Depends(get_current_user),
    creative_service: CreativeService = Depends()
):
    campaign = await planner_service.get_campaign(campaign_id)
    if campaign.project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Calculate total credit cost
    total_cost = creative_service.calculate_bulk_generation_cost(
        campaign, generation_config
    )
    
    # Reserve credits
    reservation_id = await credit_service.reserve_credits(
        current_user.id, total_cost, "bulk_creative_generation"
    )
    
    # Start background generation task
    task_id = await creative_service.start_bulk_generation(
        campaign_id, generation_config, reservation_id
    )
    
    return {
        "task_id": task_id,
        "estimated_cost": total_cost,
        "estimated_assets": generation_config.asset_count
    }
```

## 2. Creative Service Implementation (backend/app/services/creative_service.py)

### 2.1 AI Creative Generation
```python
from google.cloud import aiplatform
from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO

class CreativeService:
    def __init__(self, db, ai_service, asset_library_service):
        self.db = db
        self.ai_service = ai_service
        self.asset_library = asset_library_service
        self.imagen_client = self._init_imagen_client()
    
    def _init_imagen_client(self):
        """Initialize Google Imagen 2 client"""
        return aiplatform.gapic.PredictionServiceClient(
            client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
        )
    
    async def generate_creative(self, project_id: int, request: CreativeGenerationRequest, reservation_id: str):
        """Generate creative asset using Google Imagen 2"""
        
        # Get project context and brand guidelines
        project_context = await self._get_project_context(project_id)
        brand_guidelines = await self._get_brand_guidelines(project_id)
        
        # Build enhanced prompt
        enhanced_prompt = await self._build_creative_prompt(
            request, project_context, brand_guidelines
        )
        
        try:
            # Generate base image with Imagen 2
            base_image = await self._generate_with_imagen(enhanced_prompt, request.format)
            
            # Apply brand elements and text overlays
            final_image = await self._apply_brand_elements(
                base_image, request, brand_guidelines
            )
            
            # Save to asset library
            asset = await self.asset_library.store_generated_asset(
                project_id, final_image, request, "ai_generated"
            )
            
            # Commit credits
            credit_cost = self.calculate_generation_cost(request)
            await self.credit_service.commit_reservation(reservation_id, credit_cost)
            
            # Record generation
            await self._record_creative_generation(
                project_id, request, asset, credit_cost
            )
            
            return asset
            
        except Exception as e:
            await self.credit_service.release_reservation(reservation_id)
            raise e
    
    def calculate_generation_cost(self, request: CreativeGenerationRequest) -> float:
        """Calculate credit cost based on format and complexity"""
        
        base_costs = {
            "facebook_post": 3.0,
            "instagram_story": 2.5,
            "instagram_post": 3.0,
            "linkedin_post": 3.5,
            "twitter_header": 4.0,
            "youtube_thumbnail": 4.5,
            "google_ad": 3.0,
            "facebook_ad": 3.5,
            "display_banner": 5.0
        }
        
        base_cost = base_costs.get(request.format, 3.0)
        
        # Adjust for complexity
        if request.style == "photorealistic":
            base_cost *= 1.5
        elif request.style == "abstract":
            base_cost *= 1.2
        
        # Adjust for custom brand elements
        if request.include_logo:
            base_cost += 0.5
        if request.custom_colors:
            base_cost += 0.3
        
        return base_cost
    
    async def _generate_with_imagen(self, prompt: str, format_type: str):
        """Generate image using Google Imagen 2"""
        
        # Get format dimensions
        dimensions = self._get_format_dimensions(format_type)
        
        # Prepare Imagen request
        instances = [{
            "prompt": prompt,
            "width": dimensions["width"],
            "height": dimensions["height"],
            "guidance_scale": 7.5,
            "num_inference_steps": 50,
            "safety_filter_level": "block_some"
        }]
        
        # Call Imagen API
        endpoint = f"projects/{self.project_id}/locations/{self.location}/publishers/google/models/imagegeneration:predict"
        
        response = self.imagen_client.predict(
            endpoint=endpoint,
            instances=instances
        )
        
        # Extract generated image
        image_data = response.predictions[0]["bytesBase64Encoded"]
        image = Image.open(BytesIO(base64.b64decode(image_data)))
        
        return image
    
    def _get_format_dimensions(self, format_type: str) -> dict:
        """Get dimensions for social media formats"""
        
        dimensions = {
            "facebook_post": {"width": 1200, "height": 630},
            "instagram_story": {"width": 1080, "height": 1920},
            "instagram_post": {"width": 1080, "height": 1080},
            "linkedin_post": {"width": 1200, "height": 627},
            "twitter_header": {"width": 1500, "height": 500},
            "youtube_thumbnail": {"width": 1280, "height": 720},
            "google_ad": {"width": 1200, "height": 628},
            "facebook_ad": {"width": 1200, "height": 628},
            "display_banner": {"width": 728, "height": 90}
        }
        
        return dimensions.get(format_type, {"width": 1200, "height": 630})
    
    async def _apply_brand_elements(self, base_image: Image, request: CreativeGenerationRequest, brand_guidelines: dict):
        """Apply brand elements, logo, and text to generated image"""
        
        # Create working copy
        final_image = base_image.copy()
        draw = ImageDraw.Draw(final_image)
        
        # Apply brand colors if specified
        if request.custom_colors and brand_guidelines.get("colors"):
            final_image = await self._apply_color_overlay(final_image, brand_guidelines["colors"])
        
        # Add logo if requested
        if request.include_logo and brand_guidelines.get("logo_url"):
            final_image = await self._add_logo(final_image, brand_guidelines["logo_url"])
        
        # Add text overlays
        if request.headline_text:
            final_image = await self._add_text_overlay(
                final_image, request.headline_text, "headline", brand_guidelines
            )
        
        if request.cta_text:
            final_image = await self._add_text_overlay(
                final_image, request.cta_text, "cta", brand_guidelines
            )
        
        return final_image
```

## 3. Social Planner Service (backend/app/services/social_planner_service.py)

### 3.1 Social Calendar Management
```python
from datetime import datetime, timedelta
from calendar import monthrange

class SocialPlannerService:
    def __init__(self, db, ai_service):
        self.db = db
        self.ai_service = ai_service
    
    async def get_social_calendar(self, project_id: int, month: str = None):
        """Get social media calendar for project"""
        
        if not month:
            month = datetime.now().strftime("%Y-%m")
        
        year, month_num = map(int, month.split("-"))
        start_date = datetime(year, month_num, 1)
        _, last_day = monthrange(year, month_num)
        end_date = datetime(year, month_num, last_day)
        
        # Get scheduled posts
        posts = await self.db.fetch_all("""
            SELECT sp.*, sc.name as campaign_name, sc.theme, sc.brand_voice
            FROM social_posts sp
            LEFT JOIN social_campaigns sc ON sp.campaign_id = sc.id
            WHERE sp.project_id = $1 
            AND sp.scheduled_date >= $2 
            AND sp.scheduled_date <= $3
            ORDER BY sp.scheduled_date
        """, project_id, start_date, end_date)
        
        # Get campaigns for the month
        campaigns = await self.db.fetch_all("""
            SELECT * FROM social_campaigns 
            WHERE project_id = $1 
            AND (start_date <= $2 AND end_date >= $3)
        """, project_id, end_date, start_date)
        
        # Build calendar structure
        calendar_data = self._build_calendar_structure(year, month_num, posts, campaigns)
        
        return calendar_data
    
    async def create_campaign(self, project_id: int, campaign_data: SocialCampaignCreate):
        """Create new social media campaign"""
        
        campaign = await self.db.fetch_one("""
            INSERT INTO social_campaigns 
            (project_id, name, theme, brand_voice, start_date, end_date, 
             target_platforms, posting_frequency, content_types)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
        """, project_id, campaign_data.name, campaign_data.theme, 
            campaign_data.brand_voice, campaign_data.start_date, 
            campaign_data.end_date, campaign_data.target_platforms,
            campaign_data.posting_frequency, campaign_data.content_types)
        
        # Generate initial post schedule
        await self._generate_campaign_schedule(campaign['id'], campaign_data)
        
        return campaign
    
    async def _generate_campaign_schedule(self, campaign_id: int, campaign_data: SocialCampaignCreate):
        """Generate posting schedule for campaign"""
        
        current_date = campaign_data.start_date
        end_date = campaign_data.end_date
        
        # Calculate posting intervals based on frequency
        interval_days = self._calculate_posting_interval(campaign_data.posting_frequency)
        
        post_slots = []
        while current_date <= end_date:
            for platform in campaign_data.target_platforms:
                for content_type in campaign_data.content_types:
                    post_slots.append({
                        "campaign_id": campaign_id,
                        "platform": platform,
                        "content_type": content_type,
                        "scheduled_date": current_date,
                        "status": "planned"
                    })
            
            current_date += timedelta(days=interval_days)
        
        # Insert post slots
        for slot in post_slots:
            await self.db.execute("""
                INSERT INTO social_posts 
                (campaign_id, platform, content_type, scheduled_date, status)
                VALUES ($1, $2, $3, $4, $5)
            """, slot["campaign_id"], slot["platform"], slot["content_type"],
                slot["scheduled_date"], slot["status"])
    
    def _calculate_posting_interval(self, frequency: str) -> int:
        """Calculate days between posts based on frequency"""
        
        intervals = {
            "daily": 1,
            "every_2_days": 2,
            "every_3_days": 3,
            "weekly": 7,
            "bi_weekly": 14
        }
        
        return intervals.get(frequency, 3)
    
    async def generate_post_ideas(self, campaign_id: int, count: int = 10):
        """Generate AI-powered post ideas for campaign"""
        
        # Get campaign details
        campaign = await self.db.fetch_one("""
            SELECT sc.*, p.domain, p.name as project_name
            FROM social_campaigns sc
            JOIN projects p ON sc.project_id = p.id
            WHERE sc.id = $1
        """, campaign_id)
        
        # Get project context
        project_context = await self._get_project_context(campaign['project_id'])
        
        # Generate ideas using AI
        ideas_prompt = f"""
        Generate {count} social media post ideas for a {campaign['theme']} campaign.
        
        Campaign Details:
        - Brand: {campaign['project_name']}
        - Theme: {campaign['theme']}
        - Brand Voice: {campaign['brand_voice']}
        - Target Platforms: {campaign['target_platforms']}
        - Content Types: {campaign['content_types']}
        
        Project Context: {project_context}
        
        For each idea, provide:
        1. Post concept/hook
        2. Caption/copy
        3. Suggested visual elements
        4. Best platform(s)
        5. Optimal posting time
        
        Format as JSON array.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(ideas_prompt)
        ideas = self._parse_post_ideas(ai_response)
        
        return ideas
```

## 4. Frontend Components (frontend/src/components/social-ads/)

### 4.1 AI Creative Studio Interface
```typescript
export const AICreativeStudio: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [creativeRequest, setCreativeRequest] = useState<CreativeRequest>({
    format: 'facebook_post',
    prompt: '',
    style: 'modern',
    include_logo: true,
    headline_text: '',
    cta_text: ''
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedAsset, setGeneratedAsset] = useState(null);
  const [estimatedCost, setEstimatedCost] = useState(0);
  
  const formatOptions = [
    { value: 'facebook_post', label: 'Facebook Post (1200x630)', cost: 3.0 },
    { value: 'instagram_story', label: 'Instagram Story (1080x1920)', cost: 2.5 },
    { value: 'instagram_post', label: 'Instagram Post (1080x1080)', cost: 3.0 },
    { value: 'linkedin_post', label: 'LinkedIn Post (1200x627)', cost: 3.5 },
    { value: 'youtube_thumbnail', label: 'YouTube Thumbnail (1280x720)', cost: 4.5 }
  ];
  
  const styleOptions = [
    { value: 'photorealistic', label: 'Photorealistic', multiplier: 1.5 },
    { value: 'modern', label: 'Modern', multiplier: 1.0 },
    { value: 'minimalist', label: 'Minimalist', multiplier: 1.0 },
    { value: 'abstract', label: 'Abstract', multiplier: 1.2 },
    { value: 'vintage', label: 'Vintage', multiplier: 1.1 }
  ];
  
  useEffect(() => {
    calculateEstimatedCost();
  }, [creativeRequest]);
  
  const calculateEstimatedCost = () => {
    const baseFormat = formatOptions.find(f => f.value === creativeRequest.format);
    const styleMultiplier = styleOptions.find(s => s.value === creativeRequest.style)?.multiplier || 1.0;
    
    let cost = (baseFormat?.cost || 3.0) * styleMultiplier;
    
    if (creativeRequest.include_logo) cost += 0.5;
    if (creativeRequest.custom_colors) cost += 0.3;
    
    setEstimatedCost(Math.round(cost * 10) / 10);
  };
  
  const handleGenerateCreative = async () => {
    setIsGenerating(true);
    
    try {
      const response = await fetch(`/api/v1/social-ads/projects/${projectId}/creative/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(creativeRequest)
      });
      
      if (response.ok) {
        const data = await response.json();
        setGeneratedAsset(data.asset);
      }
    } catch (error) {
      console.error('Creative generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };
  
  return (
    <div className="ai-creative-studio">
      <div className="studio-header">
        <h2>AI Creative Studio</h2>
        <p>Generate on-brand creative assets using Google Imagen 2</p>
      </div>
      
      <div className="studio-layout">
        <div className="creative-form">
          <div className="form-section">
            <h3>Format & Style</h3>
            
            <div className="form-group">
              <label>Format</label>
              <select
                value={creativeRequest.format}
                onChange={(e) => setCreativeRequest({...creativeRequest, format: e.target.value})}
              >
                {formatOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            
            <div className="form-group">
              <label>Style</label>
              <select
                value={creativeRequest.style}
                onChange={(e) => setCreativeRequest({...creativeRequest, style: e.target.value})}
              >
                {styleOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          
          <div className="form-section">
            <h3>Creative Brief</h3>
            
            <div className="form-group">
              <label>Visual Description</label>
              <textarea
                value={creativeRequest.prompt}
                onChange={(e) => setCreativeRequest({...creativeRequest, prompt: e.target.value})}
                placeholder="e.g., a futuristic cityscape with neon lights for a tech product launch"
                rows={4}
              />
            </div>
            
            <div className="form-group">
              <label>Headline Text</label>
              <input
                type="text"
                value={creativeRequest.headline_text}
                onChange={(e) => setCreativeRequest({...creativeRequest, headline_text: e.target.value})}
                placeholder="Main headline for the creative"
              />
            </div>
            
            <div className="form-group">
              <label>Call-to-Action</label>
              <input
                type="text"
                value={creativeRequest.cta_text}
                onChange={(e) => setCreativeRequest({...creativeRequest, cta_text: e.target.value})}
                placeholder="e.g., Learn More, Shop Now, Get Started"
              />
            </div>
          </div>
          
          <div className="form-section">
            <h3>Brand Elements</h3>
            
            <div className="checkbox-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={creativeRequest.include_logo}
                  onChange={(e) => setCreativeRequest({...creativeRequest, include_logo: e.target.checked})}
                />
                Include Brand Logo (+0.5 credits)
              </label>
              
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={creativeRequest.custom_colors}
                  onChange={(e) => setCreativeRequest({...creativeRequest, custom_colors: e.target.checked})}
                />
                Use Brand Colors (+0.3 credits)
              </label>
            </div>
          </div>
          
          <div className="generation-controls">
            <div className="cost-estimate">
              <span>Estimated Cost: {estimatedCost} credits</span>
            </div>
            
            <button
              onClick={handleGenerateCreative}
              disabled={isGenerating || !creativeRequest.prompt}
              className="generate-button"
            >
              {isGenerating ? 'Generating...' : `Generate Creative (${estimatedCost} credits)`}
            </button>
          </div>
        </div>
        
        <div className="preview-panel">
          {generatedAsset ? (
            <GeneratedAssetPreview asset={generatedAsset} />
          ) : (
            <div className="preview-placeholder">
              <div className="placeholder-content">
                <ImageIcon size={64} />
                <p>Generated creative will appear here</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
```

### 4.2 Social Planner Calendar
```typescript
export const SocialPlannerCalendar: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [calendarData, setCalendarData] = useState(null);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [viewMode, setViewMode] = useState<'month' | 'week'>('month');
  const [showCampaignModal, setShowCampaignModal] = useState(false);
  
  useEffect(() => {
    loadCalendarData();
  }, [projectId, selectedDate]);
  
  const loadCalendarData = async () => {
    const month = selectedDate.toISOString().slice(0, 7);
    const response = await fetch(`/api/v1/social-ads/projects/${projectId}/social-planner?month=${month}`);
    const data = await response.json();
    setCalendarData(data.calendar);
  };
  
  const handleDateClick = (date: Date) => {
    setSelectedDate(date);
    // Show post details or creation modal
  };
  
  const handleCreateCampaign = async (campaignData: any) => {
    const response = await fetch(`/api/v1/social-ads/projects/${projectId}/social-planner/campaigns`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(campaignData)
    });
    
    if (response.ok) {
      await loadCalendarData();
      setShowCampaignModal(false);
    }
  };
  
  return (
    <div className="social-planner-calendar">
      <div className="calendar-header">
        <h2>Social Media Planner</h2>
        <div className="calendar-controls">
          <div className="view-toggle">
            <button 
              className={viewMode === 'month' ? 'active' : ''}
              onClick={() => setViewMode('month')}
            >
              Month
            </button>
            <button 
              className={viewMode === 'week' ? 'active' : ''}
              onClick={() => setViewMode('week')}
            >
              Week
            </button>
          </div>
          
          <div className="date-navigation">
            <button onClick={() => navigateMonth(-1)}>‹</button>
            <span>{selectedDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}</span>
            <button onClick={() => navigateMonth(1)}>›</button>
          </div>
          
          <button onClick={() => setShowCampaignModal(true)}>
            Create Campaign
          </button>
        </div>
      </div>
      
      <div className="calendar-grid">
        {viewMode === 'month' ? (
          <MonthView 
            calendarData={calendarData}
            selectedDate={selectedDate}
            onDateClick={handleDateClick}
          />
        ) : (
          <WeekView 
            calendarData={calendarData}
            selectedDate={selectedDate}
            onDateClick={handleDateClick}
          />
        )}
      </div>
      
      <div className="calendar-sidebar">
        <CampaignsList projectId={projectId} />
        <PostIdeasPanel projectId={projectId} />
      </div>
      
      {showCampaignModal && (
        <CreateCampaignModal
          onClose={() => setShowCampaignModal(false)}
          onSubmit={handleCreateCampaign}
        />
      )}
    </div>
  );
};
```

## Next Steps
Proceed to **11_MARKET_RESEARCH_TOOLS.md** for competitor analysis and market explorer implementation.
