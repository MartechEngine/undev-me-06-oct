# AI Workspace and Assistant

## Overview
Complete AI workspace implementation following the project structure and aligned with sitemap.md specifications for Global AI Assistant, strategy generator, and prompt library.

## 1. Backend Structure (backend/app/api/v1/routers/ai_workspace.py)

### 1.1 AI Workspace Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException, WebSocket
from app.services.ai_service import AIService
from app.services.strategy_service import StrategyService
from app.services.prompt_service import PromptService

router = APIRouter(prefix="/ai-workspace", tags=["ai-workspace"])

@router.post("/projects/{project_id}/strategy")
async def generate_strategy(
    project_id: int,
    strategy_request: StrategyGenerationRequest,
    current_user = Depends(get_current_user),
    strategy_service: StrategyService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Reserve credits for strategy generation
    credit_cost = 10.0  # Strategy generation cost
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "strategy_generation"
    )
    
    try:
        strategy = await strategy_service.generate_comprehensive_strategy(
            project_id, strategy_request, reservation_id
        )
        return {"strategy": strategy}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.websocket("/chat/{project_id}")
async def global_ai_chat(
    websocket: WebSocket,
    project_id: int,
    ai_service: AIService = Depends()
):
    await websocket.accept()
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message = data.get("message")
            context = data.get("context", {})
            
            # Process with AI
            response = await ai_service.process_chat_message(
                project_id, message, context
            )
            
            # Send response back
            await websocket.send_json({
                "type": "ai_response",
                "message": response.message,
                "suggestions": response.suggestions,
                "actions": response.actions
            })
            
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
    finally:
        await websocket.close()

@router.get("/prompts")
async def get_user_prompts(
    current_user = Depends(get_current_user),
    prompt_service: PromptService = Depends()
):
    prompts = await prompt_service.get_user_prompts(current_user.id)
    return {"prompts": prompts}

@router.post("/prompts")
async def create_custom_prompt(
    prompt_data: CustomPromptCreate,
    current_user = Depends(get_current_user),
    prompt_service: PromptService = Depends()
):
    prompt = await prompt_service.create_user_prompt(current_user.id, prompt_data)
    return {"prompt": prompt}
```

## 2. Global AI Assistant Service (backend/app/services/global_ai_assistant.py)

### 2.1 AI Assistant Implementation
```python
from app.prompts.system.core_persona import CORE_PERSONA_PROMPT
from app.services.project_memory_service import ProjectMemoryService

class GlobalAIAssistant:
    def __init__(self, db, ai_service, project_memory: ProjectMemoryService):
        self.db = db
        self.ai_service = ai_service
        self.project_memory = project_memory
    
    async def process_chat_message(self, project_id: int, message: str, context: dict):
        """Process chat message with project context"""
        
        # Get project memory and context
        project_context = await self.project_memory.get_project_context(project_id)
        
        # Determine intent and extract entities
        intent = await self._analyze_message_intent(message)
        
        # Route to appropriate handler
        if intent.type == "question":
            return await self._handle_question(message, project_context, intent)
        elif intent.type == "action_request":
            return await self._handle_action_request(message, project_context, intent)
        elif intent.type == "analysis_request":
            return await self._handle_analysis_request(message, project_context, intent)
        else:
            return await self._handle_general_conversation(message, project_context)
    
    async def _analyze_message_intent(self, message: str):
        """Analyze user message to determine intent"""
        
        intent_analysis_prompt = f"""
        Analyze this user message and determine the intent:
        Message: "{message}"
        
        Classify as one of:
        - question: User asking for information
        - action_request: User wants to perform an action
        - analysis_request: User wants analysis of data
        - general: General conversation
        
        Extract relevant entities (keywords, pages, competitors, etc.)
        
        Return JSON format:
        {{
            "type": "intent_type",
            "confidence": 0.95,
            "entities": ["entity1", "entity2"],
            "parameters": {{"key": "value"}}
        }}
        """
        
        response = await self.ai_service._call_vertex_ai(intent_analysis_prompt)
        return self._parse_intent_response(response)
    
    async def _handle_question(self, message: str, context: dict, intent):
        """Handle information questions"""
        
        # Search project memory for relevant information
        relevant_data = await self.project_memory.search_relevant_data(
            context["project_id"], intent.entities
        )
        
        # Generate contextual response
        response_prompt = f"""
        {CORE_PERSONA_PROMPT}
        
        Project Context: {context}
        Relevant Data: {relevant_data}
        User Question: "{message}"
        
        Provide a helpful, accurate answer based on the project data.
        If you don't have enough information, suggest specific actions.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(response_prompt)
        
        return AIResponse(
            message=ai_response,
            suggestions=self._extract_suggestions(ai_response),
            actions=[]
        )
    
    async def _handle_action_request(self, message: str, context: dict, intent):
        """Handle action requests like 'run audit', 'create content'"""
        
        available_actions = {
            "run_audit": self._suggest_audit_action,
            "create_content": self._suggest_content_action,
            "analyze_competitors": self._suggest_competitor_action,
            "track_keywords": self._suggest_keyword_action
        }
        
        # Determine specific action
        action_type = self._map_intent_to_action(intent)
        
        if action_type in available_actions:
            action_handler = available_actions[action_type]
            return await action_handler(context, intent)
        else:
            return AIResponse(
                message="I can help you with site audits, content creation, competitor analysis, and keyword tracking. What would you like to do?",
                suggestions=[
                    "Run a site audit",
                    "Create content brief",
                    "Analyze competitors",
                    "Track new keywords"
                ],
                actions=[]
            )
    
    async def _suggest_audit_action(self, context: dict, intent):
        """Suggest audit-related actions"""
        
        project_id = context["project_id"]
        
        # Check recent audit status
        recent_audit = await self.project_memory.get_latest_audit(project_id)
        
        if recent_audit and recent_audit.completed_at > datetime.utcnow() - timedelta(days=7):
            message = f"Your last audit was {recent_audit.completed_at.strftime('%B %d')}. The results show a DCS score of {recent_audit.dcs_score}/35. Would you like to run a new audit or review the current results?"
            actions = [
                {"type": "navigate", "target": f"/app/{project_id}/dcs-acs"},
                {"type": "start_scan", "scan_type": "quick"}
            ]
        else:
            message = "I recommend running a site audit to get current performance insights. This will analyze your site's technical SEO, content quality, and overall health."
            actions = [
                {"type": "start_scan", "scan_type": "quick", "estimated_credits": 5},
                {"type": "start_scan", "scan_type": "deep", "estimated_credits": 25}
            ]
        
        return AIResponse(
            message=message,
            suggestions=["Run quick audit (5 credits)", "Run deep audit (25 credits)", "View last audit results"],
            actions=actions
        )
```

## 3. Strategy Generation Service (backend/app/services/strategy_service.py)

### 3.1 Strategy Service Implementation
```python
from app.prompts.features.ai_workspace.generate_strategy import STRATEGY_GENERATION_PROMPT

class StrategyService:
    def __init__(self, db, ai_service, project_memory: ProjectMemoryService):
        self.db = db
        self.ai_service = ai_service
        self.project_memory = project_memory
    
    async def generate_comprehensive_strategy(self, project_id: int, request: StrategyGenerationRequest, reservation_id: str):
        """Generate comprehensive SEO/content strategy"""
        
        # Gather all project data
        project_data = await self._gather_project_intelligence(project_id)
        
        # Generate strategy using AI
        strategy_prompt = self._build_strategy_prompt(request, project_data)
        
        try:
            strategy_response = await self.ai_service._call_vertex_ai(strategy_prompt, "text-bison-32k")
            
            # Parse and structure strategy
            strategy = self._parse_strategy_response(strategy_response)
            
            # Store strategy
            strategy_id = await self._store_strategy(project_id, strategy, request)
            
            # Commit credits
            await self.credit_service.commit_reservation(reservation_id, 10.0)
            
            return {
                "id": strategy_id,
                "strategy": strategy,
                "generated_at": datetime.utcnow(),
                "request": request
            }
            
        except Exception as e:
            await self.credit_service.release_reservation(reservation_id)
            raise e
    
    async def _gather_project_intelligence(self, project_id: int):
        """Gather comprehensive project data for strategy generation"""
        
        # Get latest scan results
        latest_scan = await self.project_memory.get_latest_scan_results(project_id)
        
        # Get keyword performance
        keyword_data = await self.project_memory.get_keyword_performance(project_id)
        
        # Get competitor insights
        competitor_data = await self.project_memory.get_competitor_analysis(project_id)
        
        # Get content performance
        content_data = await self.project_memory.get_content_performance(project_id)
        
        # Get traffic and engagement data
        analytics_data = await self.project_memory.get_analytics_summary(project_id)
        
        return {
            "scan_results": latest_scan,
            "keywords": keyword_data,
            "competitors": competitor_data,
            "content": content_data,
            "analytics": analytics_data
        }
    
    def _build_strategy_prompt(self, request: StrategyGenerationRequest, project_data: dict):
        """Build comprehensive strategy generation prompt"""
        
        return STRATEGY_GENERATION_PROMPT.format(
            goal=request.goal,
            timeframe=request.timeframe,
            focus_areas=", ".join(request.focus_areas),
            current_dcs_score=project_data["scan_results"].get("dcs_score", "N/A"),
            current_acs_score=project_data["scan_results"].get("acs_score", "N/A"),
            top_issues=project_data["scan_results"].get("top_issues", []),
            keyword_performance=project_data["keywords"],
            competitor_insights=project_data["competitors"],
            content_gaps=project_data["content"],
            traffic_trends=project_data["analytics"]
        )
    
    def _parse_strategy_response(self, response: str):
        """Parse AI response into structured strategy"""
        
        import re
        
        strategy = {
            "executive_summary": "",
            "current_state_analysis": {},
            "strategic_recommendations": [],
            "action_plan": [],
            "success_metrics": [],
            "timeline": {}
        }
        
        # Extract sections using regex patterns
        sections = {
            "executive_summary": r"## Executive Summary\n(.*?)(?=\n##|\n$)",
            "current_state": r"## Current State Analysis\n(.*?)(?=\n##|\n$)",
            "recommendations": r"## Strategic Recommendations\n(.*?)(?=\n##|\n$)",
            "action_plan": r"## Action Plan\n(.*?)(?=\n##|\n$)",
            "metrics": r"## Success Metrics\n(.*?)(?=\n##|\n$)",
            "timeline": r"## Timeline\n(.*?)(?=\n##|\n$)"
        }
        
        for section, pattern in sections.items():
            match = re.search(pattern, response, re.DOTALL | re.IGNORECASE)
            if match:
                content = match.group(1).strip()
                
                if section == "recommendations":
                    strategy["strategic_recommendations"] = self._parse_recommendations(content)
                elif section == "action_plan":
                    strategy["action_plan"] = self._parse_action_items(content)
                elif section == "metrics":
                    strategy["success_metrics"] = self._parse_metrics(content)
                else:
                    strategy[section] = content
        
        return strategy
```

## 4. Frontend Components (frontend/src/components/ai-workspace/)

### 4.1 Global AI Assistant Component
```typescript
export const GlobalAIAssistant: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [websocket, setWebsocket] = useState<WebSocket | null>(null);
  const { currentProject } = useProject();
  
  useEffect(() => {
    if (isOpen && currentProject && !websocket) {
      connectWebSocket();
    }
    
    return () => {
      if (websocket) {
        websocket.close();
      }
    };
  }, [isOpen, currentProject]);
  
  const connectWebSocket = () => {
    const ws = new WebSocket(`/api/v1/ai-workspace/chat/${currentProject.id}`);
    
    ws.onopen = () => {
      setWebsocket(ws);
      // Send initial context
      ws.send(JSON.stringify({
        type: 'context',
        context: {
          current_page: window.location.pathname,
          project_id: currentProject.id
        }
      }));
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'ai_response') {
        setMessages(prev => [...prev, {
          id: Date.now(),
          type: 'ai',
          content: data.message,
          suggestions: data.suggestions,
          actions: data.actions,
          timestamp: new Date()
        }]);
        setIsTyping(false);
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsTyping(false);
    };
  };
  
  const sendMessage = async () => {
    if (!inputMessage.trim() || !websocket) return;
    
    const userMessage = {
      id: Date.now(),
      type: 'user' as const,
      content: inputMessage,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setIsTyping(true);
    
    // Send to AI
    websocket.send(JSON.stringify({
      message: inputMessage,
      context: {
        current_page: window.location.pathname,
        project_id: currentProject.id
      }
    }));
    
    setInputMessage('');
  };
  
  const handleActionClick = async (action: AIAction) => {
    if (action.type === 'navigate') {
      window.location.href = action.target;
    } else if (action.type === 'start_scan') {
      // Show confirmation with credit cost
      const confirmed = window.confirm(
        `Start ${action.scan_type} scan? This will cost ${action.estimated_credits} credits.`
      );
      if (confirmed) {
        // Trigger scan
        await startScan(currentProject.id, action.scan_type);
      }
    }
  };
  
  return (
    <>
      {/* Floating AI Button */}
      <button 
        className="ai-assistant-trigger"
        onClick={() => setIsOpen(true)}
      >
        <AIIcon />
      </button>
      
      {/* AI Chat Panel */}
      {isOpen && (
        <div className="ai-assistant-panel">
          <div className="panel-header">
            <h3>AI Assistant</h3>
            <button onClick={() => setIsOpen(false)}>×</button>
          </div>
          
          <div className="chat-messages">
            {messages.map(message => (
              <div key={message.id} className={`message ${message.type}`}>
                <div className="message-content">
                  {message.content}
                </div>
                
                {message.suggestions && (
                  <div className="message-suggestions">
                    {message.suggestions.map((suggestion, index) => (
                      <button 
                        key={index}
                        onClick={() => setInputMessage(suggestion)}
                        className="suggestion-chip"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                )}
                
                {message.actions && (
                  <div className="message-actions">
                    {message.actions.map((action, index) => (
                      <button
                        key={index}
                        onClick={() => handleActionClick(action)}
                        className="action-button"
                      >
                        {action.label || action.type}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            
            {isTyping && (
              <div className="message ai typing">
                <div className="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            )}
          </div>
          
          <div className="chat-input">
            <input
              type="text"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Ask me anything about your project..."
            />
            <button onClick={sendMessage} disabled={!inputMessage.trim()}>
              Send
            </button>
          </div>
        </div>
      )}
    </>
  );
};
```

### 4.2 Strategy Generator Component
```typescript
export const StrategyGenerator: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [strategyRequest, setStrategyRequest] = useState<StrategyRequest>({
    goal: '',
    timeframe: '3_months',
    focus_areas: []
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedStrategy, setGeneratedStrategy] = useState(null);
  
  const focusAreaOptions = [
    'technical_seo',
    'content_optimization',
    'keyword_strategy',
    'competitor_analysis',
    'link_building',
    'local_seo',
    'conversion_optimization'
  ];
  
  const handleGenerateStrategy = async () => {
    setIsGenerating(true);
    
    try {
      const response = await fetch(`/api/v1/ai-workspace/projects/${projectId}/strategy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(strategyRequest)
      });
      
      if (response.ok) {
        const data = await response.json();
        setGeneratedStrategy(data.strategy);
      }
    } catch (error) {
      console.error('Strategy generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };
  
  return (
    <div className="strategy-generator">
      <div className="generator-header">
        <h2>AI Strategy Generator</h2>
        <p>Generate a comprehensive SEO and content strategy based on your project data</p>
      </div>
      
      <div className="strategy-form">
        <div className="form-group">
          <label>Primary Goal</label>
          <textarea
            value={strategyRequest.goal}
            onChange={(e) => setStrategyRequest({...strategyRequest, goal: e.target.value})}
            placeholder="e.g., Increase organic traffic by 50% and improve conversion rates"
          />
        </div>
        
        <div className="form-group">
          <label>Timeframe</label>
          <select
            value={strategyRequest.timeframe}
            onChange={(e) => setStrategyRequest({...strategyRequest, timeframe: e.target.value})}
          >
            <option value="1_month">1 Month</option>
            <option value="3_months">3 Months</option>
            <option value="6_months">6 Months</option>
            <option value="12_months">12 Months</option>
          </select>
        </div>
        
        <div className="form-group">
          <label>Focus Areas</label>
          <div className="checkbox-group">
            {focusAreaOptions.map(area => (
              <label key={area} className="checkbox-label">
                <input
                  type="checkbox"
                  checked={strategyRequest.focus_areas.includes(area)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setStrategyRequest({
                        ...strategyRequest,
                        focus_areas: [...strategyRequest.focus_areas, area]
                      });
                    } else {
                      setStrategyRequest({
                        ...strategyRequest,
                        focus_areas: strategyRequest.focus_areas.filter(a => a !== area)
                      });
                    }
                  }}
                />
                {area.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
              </label>
            ))}
          </div>
        </div>
        
        <button 
          onClick={handleGenerateStrategy}
          disabled={isGenerating || !strategyRequest.goal}
          className="generate-button"
        >
          {isGenerating ? 'Generating Strategy...' : 'Generate Strategy (10 credits)'}
        </button>
      </div>
      
      {generatedStrategy && (
        <StrategyDisplay strategy={generatedStrategy} />
      )}
    </div>
  );
};
```

## Next Steps
Proceed to **10_CREATIVE_AND_SOCIAL_TOOLS.md** for creative studio and social content generation implementation.
