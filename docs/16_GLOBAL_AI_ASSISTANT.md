# Global AI Assistant

## Overview
Global AI assistant implementation with chat interface, context awareness, and strategic guidance aligned with sitemap.md specifications.

## 1. Backend Structure (backend/app/api/v1/routers/ai_assistant.py)

### 1.1 AI Assistant Router Implementation
```python
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from app.services.ai_assistant_service import AIAssistantService
from app.db.schemas.ai_assistant import ChatMessage, StrategyRequest

router = APIRouter(prefix="/ai-assistant", tags=["ai-assistant"])

@router.websocket("/chat/{project_id}")
async def chat_websocket(
    websocket: WebSocket,
    project_id: int,
    current_user = Depends(get_current_user_ws),
    ai_assistant: AIAssistantService = Depends()
):
    await websocket.accept()
    
    try:
        # Initialize chat session
        session_id = await ai_assistant.create_chat_session(project_id, current_user.id)
        
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message = ChatMessage(**data)
            
            # Process message and get response
            response = await ai_assistant.process_chat_message(
                session_id, message, current_user.id
            )
            
            # Send response back to client
            await websocket.send_json({
                "type": "assistant_response",
                "content": response.content,
                "suggestions": response.suggestions,
                "context_used": response.context_used
            })
            
    except WebSocketDisconnect:
        await ai_assistant.close_chat_session(session_id)

@router.post("/projects/{project_id}/strategy-generation")
async def generate_strategy(
    project_id: int,
    strategy_request: StrategyRequest,
    current_user = Depends(get_current_user),
    ai_assistant: AIAssistantService = Depends()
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
        strategy = await ai_assistant.generate_comprehensive_strategy(
            project_id, strategy_request, reservation_id
        )
        return {"strategy": strategy, "credits_used": credit_cost}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/chat-history")
async def get_chat_history(
    project_id: int,
    limit: int = 50,
    current_user = Depends(get_current_user),
    ai_assistant: AIAssistantService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    history = await ai_assistant.get_chat_history(project_id, current_user.id, limit)
    return {"history": history}

@router.post("/projects/{project_id}/context-analysis")
async def analyze_project_context(
    project_id: int,
    current_user = Depends(get_current_user),
    ai_assistant: AIAssistantService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    context_analysis = await ai_assistant.analyze_project_context(project_id)
    return {"analysis": context_analysis}
```

## 2. AI Assistant Service (backend/app/services/ai_assistant_service.py)

### 2.1 Core AI Assistant Implementation
```python
from app.services.ai_service import AIService
from app.services.project_context_service import ProjectContextService
import json
from datetime import datetime, timedelta

class AIAssistantService:
    def __init__(self, db, ai_service: AIService, context_service: ProjectContextService):
        self.db = db
        self.ai_service = ai_service
        self.context_service = context_service
        self.conversation_memory = {}
    
    async def create_chat_session(self, project_id: int, user_id: int) -> str:
        """Create new chat session"""
        
        session_id = f"chat_{project_id}_{user_id}_{int(datetime.utcnow().timestamp())}"
        
        # Initialize conversation context
        project_context = await self.context_service.get_project_context(project_id)
        
        self.conversation_memory[session_id] = {
            "project_id": project_id,
            "user_id": user_id,
            "context": project_context,
            "messages": [],
            "created_at": datetime.utcnow()
        }
        
        return session_id
    
    async def process_chat_message(self, session_id: str, message: ChatMessage, user_id: int):
        """Process chat message and generate AI response"""
        
        if session_id not in self.conversation_memory:
            raise ValueError("Invalid session ID")
        
        session = self.conversation_memory[session_id]
        
        # Add user message to conversation
        session["messages"].append({
            "role": "user",
            "content": message.content,
            "timestamp": datetime.utcnow()
        })
        
        # Generate contextual response
        response = await self._generate_contextual_response(session, message)
        
        # Add assistant response to conversation
        session["messages"].append({
            "role": "assistant",
            "content": response.content,
            "timestamp": datetime.utcnow(),
            "context_used": response.context_used
        })
        
        # Store conversation in database
        await self._store_chat_message(session_id, message, response)
        
        return response
    
    async def _generate_contextual_response(self, session: dict, message: ChatMessage):
        """Generate AI response with project context"""
        
        project_context = session["context"]
        conversation_history = session["messages"][-10:]  # Last 10 messages
        
        # Build context-aware prompt
        context_prompt = f"""
        You are an AI marketing assistant helping with project: {project_context['project_name']}
        Domain: {project_context['domain']}
        
        Current Project Status:
        - DCS Score: {project_context.get('dcs_score', 'Not available')}
        - Active Campaigns: {len(project_context.get('campaigns', []))}
        - Recent Activity: {project_context.get('recent_activity', 'None')}
        
        Project Goals: {project_context.get('goals', 'Not specified')}
        
        Conversation History:
        {self._format_conversation_history(conversation_history)}
        
        User Message: {message.content}
        
        Provide helpful, actionable advice specific to this project. Include:
        1. Direct answer to the user's question
        2. Relevant suggestions based on project context
        3. Next steps or action items if applicable
        
        Be conversational, helpful, and specific to their marketing goals.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(context_prompt, "text-bison-32k")
        
        # Extract suggestions and context used
        response_data = self._parse_ai_response(ai_response)
        
        # Generate contextual suggestions
        suggestions = await self._generate_contextual_suggestions(project_context, message)
        
        return AIAssistantResponse(
            content=response_data["content"],
            suggestions=suggestions,
            context_used=response_data.get("context_used", [])
        )
    
    async def generate_comprehensive_strategy(self, project_id: int, request: StrategyRequest, reservation_id: str):
        """Generate comprehensive marketing strategy"""
        
        # Gather comprehensive project data
        project_data = await self._gather_strategy_data(project_id)
        
        # Generate strategy using AI
        strategy = await self._generate_ai_strategy(project_data, request)
        
        # Create strategy document
        strategy_doc = await self._create_strategy_document(project_id, strategy)
        
        # Store strategy
        strategy_id = await self._store_strategy(project_id, strategy_doc)
        
        # Commit credits
        await self.credit_service.commit_reservation(reservation_id, 10.0)
        
        return {
            "strategy_id": strategy_id,
            "strategy": strategy_doc,
            "generated_at": datetime.utcnow()
        }
    
    async def _gather_strategy_data(self, project_id: int):
        """Gather comprehensive data for strategy generation"""
        
        strategy_data = {}
        
        # Project basics
        strategy_data["project"] = await self._get_project_details(project_id)
        
        # Current performance
        strategy_data["performance"] = await self._get_performance_metrics(project_id)
        
        # SEO data
        strategy_data["seo"] = await self._get_seo_analysis(project_id)
        
        # Content analysis
        strategy_data["content"] = await self._get_content_analysis(project_id)
        
        # Competitor insights
        strategy_data["competitors"] = await self._get_competitor_data(project_id)
        
        # Market research
        strategy_data["market"] = await self._get_market_insights(project_id)
        
        return strategy_data
    
    async def _generate_ai_strategy(self, project_data: dict, request: StrategyRequest):
        """Generate comprehensive marketing strategy using AI"""
        
        strategy_prompt = f"""
        Generate a comprehensive marketing strategy for the following project:
        
        Project Data:
        {json.dumps(project_data, indent=2)}
        
        Strategy Requirements:
        - Focus Areas: {', '.join(request.focus_areas)}
        - Timeline: {request.timeline}
        - Budget Considerations: {request.budget_level}
        - Goals: {', '.join(request.goals)}
        
        Generate a detailed strategy with:
        1. Executive Summary
        2. Situation Analysis
        3. Strategic Objectives
        4. Target Audience Definition
        5. Marketing Mix Strategy (4Ps)
        6. Digital Marketing Tactics
        7. Content Strategy
        8. SEO Strategy
        9. Performance Metrics & KPIs
        10. Implementation Timeline
        11. Budget Allocation Recommendations
        12. Risk Assessment & Mitigation
        
        Format as structured JSON with actionable recommendations.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(strategy_prompt, "text-bison-32k")
        
        return self._parse_strategy_response(ai_response)
    
    async def _generate_contextual_suggestions(self, project_context: dict, message: ChatMessage):
        """Generate contextual suggestions based on project state"""
        
        suggestions = []
        
        # DCS Score-based suggestions
        if project_context.get("dcs_score", 0) < 70:
            suggestions.append({
                "type": "improvement",
                "title": "Improve DCS Score",
                "description": "Your site score could be improved. Run a new scan to identify issues.",
                "action": "run_dcs_scan"
            })
        
        # Content suggestions
        if len(project_context.get("recent_content", [])) < 3:
            suggestions.append({
                "type": "content",
                "title": "Create More Content",
                "description": "Regular content creation helps with SEO and engagement.",
                "action": "open_content_studio"
            })
        
        # SEO suggestions
        if not project_context.get("keywords_tracked"):
            suggestions.append({
                "type": "seo",
                "title": "Track Keywords",
                "description": "Start tracking important keywords for your industry.",
                "action": "setup_keyword_tracking"
            })
        
        return suggestions
    
    async def analyze_project_context(self, project_id: int):
        """Analyze current project context and provide insights"""
        
        context = await self.context_service.get_project_context(project_id)
        
        analysis_prompt = f"""
        Analyze the following project context and provide insights:
        
        {json.dumps(context, indent=2)}
        
        Provide analysis on:
        1. Current performance status
        2. Key strengths and weaknesses
        3. Immediate opportunities
        4. Recommended next steps
        5. Priority areas for improvement
        
        Format as structured analysis with actionable insights.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(analysis_prompt, "text-bison-32k")
        
        return self._parse_context_analysis(ai_response)
```

## 3. Frontend Components (frontend/src/components/ai-assistant/)

### 3.1 Global AI Assistant Chat
```typescript
export const GlobalAIAssistant: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [websocket, setWebsocket] = useState<WebSocket | null>(null);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  
  useEffect(() => {
    if (isOpen && !websocket) {
      connectWebSocket();
    }
    
    return () => {
      if (websocket) {
        websocket.close();
      }
    };
  }, [isOpen]);
  
  const connectWebSocket = () => {
    const ws = new WebSocket(`ws://localhost:8000/api/v1/ai-assistant/chat/${projectId}`);
    
    ws.onopen = () => {
      console.log('AI Assistant connected');
      setWebsocket(ws);
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'assistant_response') {
        setMessages(prev => [...prev, {
          id: Date.now(),
          role: 'assistant',
          content: data.content,
          timestamp: new Date()
        }]);
        
        setSuggestions(data.suggestions || []);
        setIsTyping(false);
      }
    };
    
    ws.onclose = () => {
      setWebsocket(null);
    };
  };
  
  const sendMessage = async () => {
    if (!inputMessage.trim() || !websocket) return;
    
    const userMessage = {
      id: Date.now(),
      role: 'user' as const,
      content: inputMessage,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setIsTyping(true);
    
    websocket.send(JSON.stringify({
      content: inputMessage,
      timestamp: new Date().toISOString()
    }));
    
    setInputMessage('');
  };
  
  const handleSuggestionClick = (suggestion: Suggestion) => {
    switch (suggestion.action) {
      case 'run_dcs_scan':
        // Navigate to DCS scan
        window.location.href = `/projects/${projectId}/dcs-scan`;
        break;
      case 'open_content_studio':
        // Navigate to content studio
        window.location.href = `/projects/${projectId}/content-studio`;
        break;
      case 'setup_keyword_tracking':
        // Navigate to SEO toolkit
        window.location.href = `/projects/${projectId}/seo-toolkit`;
        break;
    }
  };
  
  return (
    <>
      {/* AI Assistant Toggle Button */}
      <button 
        className="ai-assistant-toggle"
        onClick={() => setIsOpen(!isOpen)}
      >
        <span className="ai-icon">🤖</span>
        AI Assistant
      </button>
      
      {/* AI Assistant Panel */}
      {isOpen && (
        <div className="ai-assistant-panel">
          <div className="panel-header">
            <h3>AI Marketing Assistant</h3>
            <button onClick={() => setIsOpen(false)}>×</button>
          </div>
          
          <div className="chat-container">
            <div className="messages-list">
              {messages.map(message => (
                <div key={message.id} className={`message ${message.role}`}>
                  <div className="message-content">
                    {message.content}
                  </div>
                  <div className="message-timestamp">
                    {message.timestamp.toLocaleTimeString()}
                  </div>
                </div>
              ))}
              
              {isTyping && (
                <div className="message assistant typing">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              )}
            </div>
            
            {suggestions.length > 0 && (
              <div className="suggestions-panel">
                <h4>Suggestions</h4>
                <div className="suggestions-list">
                  {suggestions.map((suggestion, index) => (
                    <button
                      key={index}
                      className="suggestion-card"
                      onClick={() => handleSuggestionClick(suggestion)}
                    >
                      <div className="suggestion-title">{suggestion.title}</div>
                      <div className="suggestion-description">{suggestion.description}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}
            
            <div className="chat-input">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                placeholder="Ask me anything about your marketing strategy..."
              />
              <button onClick={sendMessage} disabled={!inputMessage.trim()}>
                Send
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
```

### 3.2 Strategy Generator Interface
```typescript
export const StrategyGenerator: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [strategyConfig, setStrategyConfig] = useState({
    focus_areas: [],
    timeline: '3_months',
    budget_level: 'medium',
    goals: []
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedStrategy, setGeneratedStrategy] = useState(null);
  
  const focusAreas = [
    'SEO Optimization',
    'Content Marketing',
    'Social Media',
    'Paid Advertising',
    'Email Marketing',
    'Conversion Optimization',
    'Brand Awareness',
    'Lead Generation'
  ];
  
  const goals = [
    'Increase Organic Traffic',
    'Improve Search Rankings',
    'Generate More Leads',
    'Boost Brand Awareness',
    'Increase Conversions',
    'Expand Market Reach',
    'Improve Customer Engagement',
    'Reduce Customer Acquisition Cost'
  ];
  
  const handleGenerateStrategy = async () => {
    setIsGenerating(true);
    
    try {
      const response = await fetch(`/api/v1/ai-assistant/projects/${projectId}/strategy-generation`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(strategyConfig)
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
        <p>Generate a comprehensive marketing strategy tailored to your project</p>
      </div>
      
      <div className="strategy-config">
        <div className="config-section">
          <h3>Focus Areas</h3>
          <div className="checkbox-grid">
            {focusAreas.map(area => (
              <label key={area} className="checkbox-item">
                <input
                  type="checkbox"
                  checked={strategyConfig.focus_areas.includes(area)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setStrategyConfig({
                        ...strategyConfig,
                        focus_areas: [...strategyConfig.focus_areas, area]
                      });
                    } else {
                      setStrategyConfig({
                        ...strategyConfig,
                        focus_areas: strategyConfig.focus_areas.filter(f => f !== area)
                      });
                    }
                  }}
                />
                {area}
              </label>
            ))}
          </div>
        </div>
        
        <div className="config-section">
          <h3>Timeline</h3>
          <select
            value={strategyConfig.timeline}
            onChange={(e) => setStrategyConfig({...strategyConfig, timeline: e.target.value})}
          >
            <option value="1_month">1 Month</option>
            <option value="3_months">3 Months</option>
            <option value="6_months">6 Months</option>
            <option value="1_year">1 Year</option>
          </select>
        </div>
        
        <div className="config-section">
          <h3>Budget Level</h3>
          <select
            value={strategyConfig.budget_level}
            onChange={(e) => setStrategyConfig({...strategyConfig, budget_level: e.target.value})}
          >
            <option value="low">Low Budget</option>
            <option value="medium">Medium Budget</option>
            <option value="high">High Budget</option>
          </select>
        </div>
        
        <div className="config-section">
          <h3>Primary Goals</h3>
          <div className="checkbox-grid">
            {goals.map(goal => (
              <label key={goal} className="checkbox-item">
                <input
                  type="checkbox"
                  checked={strategyConfig.goals.includes(goal)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setStrategyConfig({
                        ...strategyConfig,
                        goals: [...strategyConfig.goals, goal]
                      });
                    } else {
                      setStrategyConfig({
                        ...strategyConfig,
                        goals: strategyConfig.goals.filter(g => g !== goal)
                      });
                    }
                  }}
                />
                {goal}
              </label>
            ))}
          </div>
        </div>
        
        <button 
          onClick={handleGenerateStrategy}
          disabled={isGenerating || strategyConfig.focus_areas.length === 0}
          className="generate-strategy-btn"
        >
          {isGenerating ? 'Generating Strategy...' : 'Generate Strategy (10 credits)'}
        </button>
      </div>
      
      {generatedStrategy && (
        <div className="generated-strategy">
          <StrategyDisplay strategy={generatedStrategy} />
        </div>
      )}
    </div>
  );
};
```

## Next Steps
Proceed to **14_SETTINGS_AND_PREFERENCES.md** for user settings, preferences, and account management implementation.
