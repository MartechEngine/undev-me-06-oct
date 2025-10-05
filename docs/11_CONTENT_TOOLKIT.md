# Content Toolkit

## Overview
Complete content toolkit implementation following the project structure and aligned with sitemap.md specifications for AI Writer Studio, content planning, and content audit features.

## 1. Backend Structure (backend/app/api/v1/routers/content_toolkit/)

### 1.1 Content Toolkit Router Structure
```
backend/app/api/v1/routers/content_toolkit/
├── __init__.py
├── content_planner.py
├── ai_writer_studio.py
├── content_audit.py
├── content_repurpose.py
└── asset_library.py
```

### 1.2 AI Writer Studio Router (ai_writer_studio.py)
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.ai_service import AIService
from app.services.content_service import ContentService
from app.db.schemas.content import ContentBriefCreate, ContentDraftCreate

router = APIRouter(prefix="/ai-writer-studio", tags=["ai-writer-studio"])

@router.post("/projects/{project_id}/briefs")
async def create_content_brief(
    project_id: int,
    brief_data: ContentBriefCreate,
    current_user = Depends(get_current_user),
    content_service: ContentService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    brief = await content_service.create_brief(project_id, current_user.id, brief_data)
    return {"brief": brief}

@router.post("/briefs/{brief_id}/generate-outline")
async def generate_content_outline(
    brief_id: int,
    current_user = Depends(get_current_user),
    ai_service: AIService = Depends(),
    content_service: ContentService = Depends()
):
    brief = await content_service.get_brief(brief_id)
    if brief.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Brief not found")
    
    # Reserve credits for AI generation
    credit_cost = 2.0  # Outline generation cost
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "content_outline"
    )
    
    try:
        outline = await ai_service.generate_content_outline(brief, reservation_id)
        
        # Update brief with generated outline
        await content_service.update_brief_outline(brief_id, outline)
        
        return {"outline": outline}
    except Exception as e:
        # Release credits on failure
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/briefs/{brief_id}/drafts")
async def create_content_draft(
    brief_id: int,
    draft_data: ContentDraftCreate,
    current_user = Depends(get_current_user),
    content_service: ContentService = Depends()
):
    brief = await content_service.get_brief(brief_id)
    if brief.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Brief not found")
    
    draft = await content_service.create_draft(brief_id, draft_data)
    return {"draft": draft}

@router.post("/drafts/{draft_id}/analyze")
async def analyze_content_draft(
    draft_id: int,
    current_user = Depends(get_current_user),
    ai_service: AIService = Depends(),
    content_service: ContentService = Depends()
):
    draft = await content_service.get_draft_with_brief(draft_id)
    if draft.brief.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Draft not found")
    
    # Analyze content for SEO, readability, etc.
    analysis = await ai_service.analyze_content(draft.content, draft.brief)
    
    # Update draft with analysis
    await content_service.update_draft_analysis(draft_id, analysis)
    
    return {"analysis": analysis}
```

## 2. AI Service Integration (backend/app/services/ai_service.py)

### 2.1 AI Service Implementation
```python
from google.cloud import aiplatform
from app.prompts.features.content_toolkit.generate_blog_outline import BLOG_OUTLINE_PROMPT
from app.prompts.features.content_toolkit.analyze_content import CONTENT_ANALYSIS_PROMPT

class AIService:
    def __init__(self, db, data_bank_service, credit_service):
        self.db = db
        self.data_bank = data_bank_service
        self.credit_service = credit_service
        self.project_id = os.getenv("GCP_PROJECT_ID")
        self.location = "us-central1"
        
        aiplatform.init(project=self.project_id, location=self.location)
    
    async def generate_content_outline(self, brief: ContentBrief, reservation_id: str):
        """Generate content outline using Vertex AI"""
        
        # Get project memory context
        project_context = await self._get_project_memory(brief.project_id)
        
        # Prepare prompt with context
        prompt = self._prepare_outline_prompt(brief, project_context)
        
        try:
            # Call Vertex AI
            response = await self._call_vertex_ai(prompt, "text-bison")
            
            # Parse outline from response
            outline = self._parse_outline_response(response)
            
            # Commit credits
            await self.credit_service.commit_reservation(reservation_id, 2.0)
            
            # Store generation record
            await self._record_ai_generation(
                brief.user_id, brief.project_id, "content_outline", 
                prompt, outline, 2.0
            )
            
            return outline
            
        except Exception as e:
            # Release credits on failure
            await self.credit_service.release_reservation(reservation_id)
            raise e
    
    async def analyze_content(self, content: str, brief: ContentBrief):
        """Analyze content for SEO, readability, and quality"""
        
        # Get SERP context for target keyword
        serp_context = await self._get_serp_context(brief.target_keyword)
        
        # Prepare analysis prompt
        prompt = self._prepare_analysis_prompt(content, brief, serp_context)
        
        # Call Vertex AI
        response = await self._call_vertex_ai(prompt, "text-bison")
        
        # Parse analysis results
        analysis = self._parse_analysis_response(response)
        
        return analysis
    
    async def _get_project_memory(self, project_id: int):
        """Get relevant project context from data bank"""
        
        # Get recent scan data
        recent_scan = await self.data_bank.retrieve_asset_if_exists(
            f"project:{project_id}:latest_scan"
        )
        
        # Get brand guidelines if available
        brand_guidelines = await self.data_bank.retrieve_asset_if_exists(
            f"project:{project_id}:brand_guidelines"
        )
        
        return {
            "recent_scan": recent_scan,
            "brand_guidelines": brand_guidelines
        }
    
    def _prepare_outline_prompt(self, brief: ContentBrief, context: dict):
        """Prepare prompt for outline generation"""
        
        return BLOG_OUTLINE_PROMPT.format(
            title=brief.title,
            target_keyword=brief.target_keyword,
            content_type=brief.content_type,
            word_count_target=brief.word_count_target,
            brief_content=brief.brief_content,
            project_context=context.get("recent_scan", {}),
            brand_guidelines=context.get("brand_guidelines", {})
        )
    
    async def _call_vertex_ai(self, prompt: str, model: str = "text-bison"):
        """Call Vertex AI with prompt"""
        
        from vertexai.language_models import TextGenerationModel
        
        model = TextGenerationModel.from_pretrained(model)
        
        response = model.predict(
            prompt,
            temperature=0.7,
            max_output_tokens=2048,
            top_k=40,
            top_p=0.95
        )
        
        return response.text
    
    def _parse_outline_response(self, response: str):
        """Parse AI response into structured outline"""
        
        import re
        import json
        
        # Try to extract JSON structure first
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Fallback to parsing markdown-style outline
        lines = response.strip().split('\n')
        outline = {"sections": []}
        
        current_section = None
        for line in lines:
            line = line.strip()
            if line.startswith('# '):
                current_section = {
                    "title": line[2:],
                    "subsections": []
                }
                outline["sections"].append(current_section)
            elif line.startswith('## ') and current_section:
                current_section["subsections"].append({
                    "title": line[3:],
                    "content_points": []
                })
            elif line.startswith('- ') and current_section and current_section["subsections"]:
                current_section["subsections"][-1]["content_points"].append(line[2:])
        
        return outline
```

## 3. Frontend Components (frontend/src/components/content-toolkit/)

### 3.1 AI Writer Studio Interface
```typescript
export const AIWriterStudio: React.FC<{ briefId: string }> = ({ briefId }) => {
  const [brief, setBrief] = useState<ContentBrief | null>(null);
  const [currentDraft, setCurrentDraft] = useState<ContentDraft | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [activePanel, setActivePanel] = useState<'brief' | 'editor' | 'assistant'>('brief');
  
  useEffect(() => {
    loadBrief();
    loadCurrentDraft();
  }, [briefId]);
  
  const loadBrief = async () => {
    const response = await fetch(`/api/v1/content-toolkit/briefs/${briefId}`);
    const data = await response.json();
    setBrief(data.brief);
  };
  
  const loadCurrentDraft = async () => {
    const response = await fetch(`/api/v1/content-toolkit/briefs/${briefId}/drafts/current`);
    if (response.ok) {
      const data = await response.json();
      setCurrentDraft(data.draft);
    }
  };
  
  const handleGenerateOutline = async () => {
    setIsGenerating(true);
    try {
      const response = await fetch(`/api/v1/content-toolkit/briefs/${briefId}/generate-outline`, {
        method: 'POST'
      });
      const data = await response.json();
      
      setBrief(prev => ({ ...prev, outline: data.outline }));
    } catch (error) {
      console.error('Outline generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };
  
  return (
    <div className="ai-writer-studio">
      <div className="studio-header">
        <h1>{brief?.title}</h1>
        <div className="studio-tabs">
          <button 
            className={activePanel === 'brief' ? 'active' : ''}
            onClick={() => setActivePanel('brief')}
          >
            Brief & Research
          </button>
          <button 
            className={activePanel === 'editor' ? 'active' : ''}
            onClick={() => setActivePanel('editor')}
          >
            Editor
          </button>
          <button 
            className={activePanel === 'assistant' ? 'active' : ''}
            onClick={() => setActivePanel('assistant')}
          >
            AI Assistant
          </button>
        </div>
      </div>
      
      <div className="studio-layout">
        <div className={`studio-panel ${activePanel === 'brief' ? 'active' : ''}`}>
          <BriefPanel 
            brief={brief}
            onGenerateOutline={handleGenerateOutline}
            isGenerating={isGenerating}
          />
        </div>
        
        <div className={`studio-panel ${activePanel === 'editor' ? 'active' : ''}`}>
          <ContentEditor 
            draft={currentDraft}
            brief={brief}
            onDraftUpdate={setCurrentDraft}
          />
        </div>
        
        <div className={`studio-panel ${activePanel === 'assistant' ? 'active' : ''}`}>
          <AIAssistantPanel 
            brief={brief}
            draft={currentDraft}
            onSuggestion={handleAISuggestion}
          />
        </div>
      </div>
    </div>
  );
};
```

### 3.2 Content Editor Component
```typescript
interface ContentEditorProps {
  draft: ContentDraft | null;
  brief: ContentBrief | null;
  onDraftUpdate: (draft: ContentDraft) => void;
}

export const ContentEditor: React.FC<ContentEditorProps> = ({ 
  draft, brief, onDraftUpdate 
}) => {
  const [content, setContent] = useState(draft?.content || '');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [autoSaveTimer, setAutoSaveTimer] = useState<NodeJS.Timeout | null>(null);
  
  useEffect(() => {
    if (draft) {
      setContent(draft.content);
      setAnalysis(draft.seo_analysis);
    }
  }, [draft]);
  
  useEffect(() => {
    // Auto-save functionality
    if (autoSaveTimer) {
      clearTimeout(autoSaveTimer);
    }
    
    const timer = setTimeout(() => {
      if (content !== draft?.content) {
        saveDraft();
      }
    }, 2000);
    
    setAutoSaveTimer(timer);
    
    return () => {
      if (timer) clearTimeout(timer);
    };
  }, [content]);
  
  const saveDraft = async () => {
    if (!brief) return;
    
    try {
      const response = await fetch(`/api/v1/content-toolkit/briefs/${brief.id}/drafts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content,
          version: (draft?.version || 0) + 1
        })
      });
      
      if (response.ok) {
        const data = await response.json();
        onDraftUpdate(data.draft);
      }
    } catch (error) {
      console.error('Auto-save failed:', error);
    }
  };
  
  const handleAnalyzeContent = async () => {
    if (!draft) return;
    
    setIsAnalyzing(true);
    try {
      const response = await fetch(`/api/v1/content-toolkit/drafts/${draft.id}/analyze`, {
        method: 'POST'
      });
      const data = await response.json();
      
      setAnalysis(data.analysis);
      onDraftUpdate({ ...draft, seo_analysis: data.analysis });
    } catch (error) {
      console.error('Content analysis failed:', error);
    } finally {
      setIsAnalyzing(false);
    }
  };
  
  return (
    <div className="content-editor">
      <div className="editor-toolbar">
        <div className="editor-stats">
          <span>Words: {content.split(/\s+/).length}</span>
          <span>Target: {brief?.word_count_target}</span>
          {analysis && (
            <span className="content-score">
              Score: {analysis.overall_score}/100
            </span>
          )}
        </div>
        
        <div className="editor-actions">
          <button onClick={handleAnalyzeContent} disabled={isAnalyzing}>
            {isAnalyzing ? 'Analyzing...' : 'Analyze Content'}
          </button>
          <button onClick={saveDraft}>Save Draft</button>
        </div>
      </div>
      
      <div className="editor-content">
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Start writing your content..."
          className="content-textarea"
        />
      </div>
      
      {analysis && (
        <div className="content-analysis">
          <ContentAnalysisPanel analysis={analysis} />
        </div>
      )}
    </div>
  );
};
```

### 3.3 Content Planner Component
```typescript
export const ContentPlanner: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [briefs, setBriefs] = useState<ContentBrief[]>([]);
  const [viewMode, setViewMode] = useState<'calendar' | 'list'>('calendar');
  const [selectedDate, setSelectedDate] = useState(new Date());
  
  useEffect(() => {
    loadContentBriefs();
  }, [projectId]);
  
  const loadContentBriefs = async () => {
    const response = await fetch(`/api/v1/content-toolkit/projects/${projectId}/briefs`);
    const data = await response.json();
    setBriefs(data.briefs);
  };
  
  const handleCreateBrief = async (briefData: Partial<ContentBrief>) => {
    const response = await fetch(`/api/v1/content-toolkit/projects/${projectId}/briefs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(briefData)
    });
    
    if (response.ok) {
      const data = await response.json();
      setBriefs([...briefs, data.brief]);
    }
  };
  
  return (
    <div className="content-planner">
      <div className="planner-header">
        <h2>Content Planner & Strategy</h2>
        <div className="planner-controls">
          <div className="view-toggle">
            <button 
              className={viewMode === 'calendar' ? 'active' : ''}
              onClick={() => setViewMode('calendar')}
            >
              Calendar
            </button>
            <button 
              className={viewMode === 'list' ? 'active' : ''}
              onClick={() => setViewMode('list')}
            >
              List
            </button>
          </div>
          <button onClick={() => setShowCreateModal(true)}>
            Create Content Brief
          </button>
        </div>
      </div>
      
      {viewMode === 'calendar' ? (
        <ContentCalendar 
          briefs={briefs}
          selectedDate={selectedDate}
          onDateSelect={setSelectedDate}
          onBriefUpdate={loadContentBriefs}
        />
      ) : (
        <ContentBriefsList 
          briefs={briefs}
          onBriefUpdate={loadContentBriefs}
        />
      )}
      
      <UnscheduledIdeasPanel 
        projectId={projectId}
        onIdeaSchedule={loadContentBriefs}
      />
    </div>
  );
};
```

## Next Steps
Proceed to **09_AI_WORKSPACE_AND_ASSISTANT.md** for Global AI Assistant and strategy generator implementation.
