# Market Research Tools

## Overview
Complete market research tools implementation following the project structure and aligned with sitemap.md specifications for competitor analysis and market explorer features.

## 1. Backend Structure (backend/app/api/v1/routers/market_research.py)

### 1.1 Market Research Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.competitor_analysis_service import CompetitorAnalysisService
from app.services.market_explorer_service import MarketExplorerService
from app.db.schemas.market_research import CompetitorAnalysisRequest, MarketExplorerRequest

router = APIRouter(prefix="/market-research", tags=["market-research"])

@router.post("/projects/{project_id}/competitor-analysis")
async def analyze_competitors(
    project_id: int,
    analysis_request: CompetitorAnalysisRequest,
    current_user = Depends(get_current_user),
    competitor_service: CompetitorAnalysisService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Calculate credit cost based on number of competitors and depth
    credit_cost = competitor_service.calculate_analysis_cost(analysis_request)
    
    # Reserve credits
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "competitor_analysis"
    )
    
    try:
        analysis_result = await competitor_service.analyze_competitors(
            project_id, analysis_request, reservation_id
        )
        return {"analysis": analysis_result, "credits_used": credit_cost}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/competitors")
async def get_tracked_competitors(
    project_id: int,
    current_user = Depends(get_current_user),
    competitor_service: CompetitorAnalysisService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    competitors = await competitor_service.get_project_competitors(project_id)
    return {"competitors": competitors}

@router.post("/projects/{project_id}/market-explorer")
async def explore_market(
    project_id: int,
    explorer_request: MarketExplorerRequest,
    current_user = Depends(get_current_user),
    market_service: MarketExplorerService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Reserve credits for market analysis
    credit_cost = 8.0  # Market exploration cost
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "market_exploration"
    )
    
    try:
        market_report = await market_service.generate_market_report(
            project_id, explorer_request, reservation_id
        )
        return {"report": market_report, "credits_used": credit_cost}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/competitor-snapshots")
async def get_competitor_snapshots(
    project_id: int,
    timeframe: str = "30d",
    current_user = Depends(get_current_user),
    competitor_service: CompetitorAnalysisService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    snapshots = await competitor_service.get_competitor_snapshots(project_id, timeframe)
    return {"snapshots": snapshots}
```

## 2. Competitor Analysis Service (backend/app/services/competitor_analysis_service.py)

### 2.1 Competitor Analysis Implementation
```python
from app.services.dcs_scoring_service import DCScoringService
from app.services.serp_analysis_service import SERPAnalysisService
import aiohttp
from datetime import datetime, timedelta

class CompetitorAnalysisService:
    def __init__(self, db, data_bank_service, dcs_service: DCScoringService):
        self.db = db
        self.data_bank = data_bank_service
        self.dcs_service = dcs_service
        self.serp_service = SERPAnalysisService(db, data_bank_service)
    
    async def analyze_competitors(self, project_id: int, request: CompetitorAnalysisRequest, reservation_id: str):
        """Perform comprehensive competitor analysis"""
        
        analysis_results = []
        
        for competitor_domain in request.competitor_domains:
            try:
                # Add competitor to tracking if not exists
                competitor_id = await self._add_or_get_competitor(project_id, competitor_domain)
                
                # Perform multi-dimensional analysis
                competitor_analysis = await self._analyze_single_competitor(
                    competitor_id, competitor_domain, request.analysis_depth
                )
                
                analysis_results.append(competitor_analysis)
                
            except Exception as e:
                print(f"Failed to analyze {competitor_domain}: {str(e)}")
                continue
        
        # Generate comparative insights
        comparative_insights = await self._generate_comparative_insights(
            project_id, analysis_results
        )
        
        # Store analysis results
        analysis_id = await self._store_analysis_results(
            project_id, analysis_results, comparative_insights
        )
        
        # Commit credits
        credit_cost = self.calculate_analysis_cost(request)
        await self.credit_service.commit_reservation(reservation_id, credit_cost)
        
        return {
            "analysis_id": analysis_id,
            "competitors": analysis_results,
            "insights": comparative_insights,
            "analyzed_at": datetime.utcnow()
        }
    
    async def _analyze_single_competitor(self, competitor_id: int, domain: str, depth: str):
        """Analyze single competitor across multiple dimensions"""
        
        analysis = {
            "competitor_id": competitor_id,
            "domain": domain,
            "technical_analysis": {},
            "content_analysis": {},
            "serp_performance": {},
            "backlink_profile": {},
            "social_presence": {}
        }
        
        # Technical SEO Analysis
        if depth in ["standard", "deep"]:
            analysis["technical_analysis"] = await self._analyze_technical_seo(domain)
        
        # Content Analysis
        if depth in ["standard", "deep"]:
            analysis["content_analysis"] = await self._analyze_content_strategy(domain)
        
        # SERP Performance Analysis
        analysis["serp_performance"] = await self._analyze_serp_performance(domain)
        
        # Backlink Analysis (deep only)
        if depth == "deep":
            analysis["backlink_profile"] = await self._analyze_backlink_profile(domain)
        
        # Social Media Presence
        if depth == "deep":
            analysis["social_presence"] = await self._analyze_social_presence(domain)
        
        return analysis
    
    async def _analyze_technical_seo(self, domain: str):
        """Analyze competitor's technical SEO"""
        
        # Check cache first
        cache_key = f"competitor_technical:{domain}"
        cached_analysis = await self.data_bank.retrieve_asset_if_exists(cache_key)
        
        if cached_analysis:
            return cached_analysis
        
        technical_analysis = {}
        
        try:
            # Page Speed Analysis
            psi_data = await self._get_pagespeed_insights(f"https://{domain}")
            technical_analysis["page_speed"] = {
                "desktop_score": psi_data.get("desktop", {}).get("performance", 0),
                "mobile_score": psi_data.get("mobile", {}).get("performance", 0),
                "core_web_vitals": psi_data.get("core_web_vitals", {})
            }
            
            # SSL and Security
            ssl_info = await self._check_ssl_security(domain)
            technical_analysis["security"] = ssl_info
            
            # Mobile Friendliness
            mobile_friendly = await self._check_mobile_friendliness(domain)
            technical_analysis["mobile_friendly"] = mobile_friendly
            
            # Structured Data
            structured_data = await self._analyze_structured_data(domain)
            technical_analysis["structured_data"] = structured_data
            
        except Exception as e:
            technical_analysis["error"] = str(e)
        
        # Cache results for 24 hours
        await self.data_bank.store_asset(
            project_id=0,  # Global cache
            asset_key=cache_key,
            data=technical_analysis,
            asset_type="competitor_technical"
        )
        
        return technical_analysis
    
    async def _analyze_content_strategy(self, domain: str):
        """Analyze competitor's content strategy"""
        
        content_analysis = {}
        
        try:
            # Crawl top pages
            top_pages = await self._crawl_top_pages(domain, limit=20)
            
            # Analyze content patterns
            content_analysis["content_types"] = await self._identify_content_types(top_pages)
            content_analysis["content_themes"] = await self._extract_content_themes(top_pages)
            content_analysis["publishing_frequency"] = await self._analyze_publishing_frequency(domain)
            content_analysis["content_length_distribution"] = await self._analyze_content_lengths(top_pages)
            
            # SEO optimization analysis
            content_analysis["seo_optimization"] = await self._analyze_content_seo(top_pages)
            
        except Exception as e:
            content_analysis["error"] = str(e)
        
        return content_analysis
    
    async def _analyze_serp_performance(self, domain: str):
        """Analyze competitor's SERP performance"""
        
        serp_analysis = {}
        
        try:
            # Get organic keywords (estimated)
            organic_keywords = await self._estimate_organic_keywords(domain)
            serp_analysis["estimated_organic_keywords"] = len(organic_keywords)
            
            # Top performing keywords
            serp_analysis["top_keywords"] = organic_keywords[:10]
            
            # SERP features presence
            serp_analysis["serp_features"] = await self._analyze_serp_features(domain)
            
            # Visibility trends
            serp_analysis["visibility_trend"] = await self._get_visibility_trend(domain)
            
        except Exception as e:
            serp_analysis["error"] = str(e)
        
        return serp_analysis
    
    def calculate_analysis_cost(self, request: CompetitorAnalysisRequest) -> float:
        """Calculate credit cost for competitor analysis"""
        
        base_cost_per_competitor = {
            "quick": 3.0,
            "standard": 8.0,
            "deep": 15.0
        }
        
        cost_per_competitor = base_cost_per_competitor.get(request.analysis_depth, 8.0)
        total_cost = len(request.competitor_domains) * cost_per_competitor
        
        return total_cost
    
    async def _generate_comparative_insights(self, project_id: int, competitor_analyses: list):
        """Generate insights comparing project with competitors"""
        
        # Get project's latest analysis
        project_analysis = await self._get_project_latest_analysis(project_id)
        
        insights = {
            "strengths": [],
            "weaknesses": [],
            "opportunities": [],
            "threats": [],
            "benchmarks": {}
        }
        
        if not project_analysis:
            return insights
        
        # Compare technical performance
        project_speed = project_analysis.get("page_speed", {})
        competitor_speeds = [c.get("technical_analysis", {}).get("page_speed", {}) 
                           for c in competitor_analyses]
        
        avg_competitor_desktop = sum(cs.get("desktop_score", 0) for cs in competitor_speeds) / len(competitor_speeds) if competitor_speeds else 0
        
        if project_speed.get("desktop_score", 0) > avg_competitor_desktop:
            insights["strengths"].append("Page speed performance above competitor average")
        else:
            insights["weaknesses"].append("Page speed performance below competitor average")
        
        # Compare content strategies
        insights["benchmarks"]["content_publishing"] = await self._benchmark_content_publishing(
            project_id, competitor_analyses
        )
        
        # Identify content gaps
        insights["opportunities"].extend(
            await self._identify_content_gaps(project_id, competitor_analyses)
        )
        
        return insights
```

## 3. Market Explorer Service (backend/app/services/market_explorer_service.py)

### 3.1 Market Analysis Implementation
```python
from app.services.ai_service import AIService

class MarketExplorerService:
    def __init__(self, db, ai_service: AIService, data_bank_service):
        self.db = db
        self.ai_service = ai_service
        self.data_bank = data_bank_service
    
    async def generate_market_report(self, project_id: int, request: MarketExplorerRequest, reservation_id: str):
        """Generate comprehensive market analysis report"""
        
        # Gather market intelligence
        market_data = await self._gather_market_intelligence(request.market_topic, request.region)
        
        # Generate AI-powered market report
        market_report = await self._generate_ai_market_report(market_data, request)
        
        # Create visualizations
        infographics = await self._generate_market_infographics(market_report)
        
        # Store report
        report_id = await self._store_market_report(project_id, market_report, infographics)
        
        # Commit credits
        await self.credit_service.commit_reservation(reservation_id, 8.0)
        
        return {
            "report_id": report_id,
            "report": market_report,
            "infographics": infographics,
            "generated_at": datetime.utcnow()
        }
    
    async def _gather_market_intelligence(self, topic: str, region: str):
        """Gather market data from multiple sources"""
        
        market_data = {
            "topic": topic,
            "region": region,
            "search_trends": {},
            "competitor_landscape": {},
            "market_size_indicators": {},
            "demographic_data": {},
            "trend_analysis": {}
        }
        
        # Search trends analysis
        market_data["search_trends"] = await self._analyze_search_trends(topic, region)
        
        # Competitor landscape
        market_data["competitor_landscape"] = await self._map_competitor_landscape(topic)
        
        # Market size indicators
        market_data["market_size_indicators"] = await self._estimate_market_size(topic, region)
        
        # Demographic analysis
        market_data["demographic_data"] = await self._analyze_target_demographics(topic)
        
        # Trend analysis
        market_data["trend_analysis"] = await self._analyze_market_trends(topic)
        
        return market_data
    
    async def _generate_ai_market_report(self, market_data: dict, request: MarketExplorerRequest):
        """Generate comprehensive market report using AI"""
        
        report_prompt = f"""
        Generate a comprehensive market analysis report for: {request.market_topic}
        Region: {request.region}
        
        Market Intelligence Data:
        {json.dumps(market_data, indent=2)}
        
        Generate a detailed report with the following sections:
        1. Executive Summary
        2. Market Size & Growth Potential
        3. Key Players & Competitive Landscape
        4. Target Audience Demographics
        5. Market Trends & Opportunities
        6. Challenges & Barriers
        7. Strategic Recommendations
        8. Key Metrics & KPIs
        
        Format as structured JSON with clear sections and actionable insights.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(report_prompt, "text-bison-32k")
        
        # Parse and structure the report
        market_report = self._parse_market_report(ai_response)
        
        return market_report
    
    async def _analyze_search_trends(self, topic: str, region: str):
        """Analyze search trends for the market topic"""
        
        # This would integrate with Google Trends API or similar
        # For now, we'll simulate the data structure
        
        trends_data = {
            "primary_keywords": [],
            "related_keywords": [],
            "seasonal_patterns": {},
            "growth_trajectory": {},
            "regional_interest": {}
        }
        
        # In a real implementation, this would call external APIs
        # to get actual search trend data
        
        return trends_data
    
    async def _generate_market_infographics(self, market_report: dict):
        """Generate visual infographics for market data"""
        
        infographics = []
        
        # Market size visualization
        if market_report.get("market_size"):
            market_size_chart = await self._create_market_size_chart(market_report["market_size"])
            infographics.append({
                "type": "market_size_chart",
                "title": "Market Size & Growth",
                "chart_data": market_size_chart,
                "export_formats": ["svg", "png", "pdf"]
            })
        
        # Competitive landscape
        if market_report.get("competitive_landscape"):
            competitor_chart = await self._create_competitor_landscape_chart(
                market_report["competitive_landscape"]
            )
            infographics.append({
                "type": "competitor_landscape",
                "title": "Competitive Landscape",
                "chart_data": competitor_chart,
                "export_formats": ["svg", "png", "pdf"]
            })
        
        # Demographics breakdown
        if market_report.get("demographics"):
            demo_chart = await self._create_demographics_chart(market_report["demographics"])
            infographics.append({
                "type": "demographics_chart",
                "title": "Target Demographics",
                "chart_data": demo_chart,
                "export_formats": ["svg", "png", "pdf"]
            })
        
        return infographics
```

## 4. Frontend Components (frontend/src/components/market-research/)

### 4.1 Competitor Analysis Dashboard
```typescript
export const CompetitorAnalysisDashboard: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [competitors, setCompetitors] = useState([]);
  const [analysisResults, setAnalysisResults] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [selectedCompetitors, setSelectedCompetitors] = useState<string[]>([]);
  
  useEffect(() => {
    loadCompetitors();
    loadLatestAnalysis();
  }, [projectId]);
  
  const loadCompetitors = async () => {
    const response = await fetch(`/api/v1/market-research/projects/${projectId}/competitors`);
    const data = await response.json();
    setCompetitors(data.competitors);
  };
  
  const loadLatestAnalysis = async () => {
    const response = await fetch(`/api/v1/market-research/projects/${projectId}/competitor-snapshots`);
    if (response.ok) {
      const data = await response.json();
      setAnalysisResults(data.snapshots);
    }
  };
  
  const handleStartAnalysis = async (analysisDepth: string) => {
    if (selectedCompetitors.length === 0) {
      alert('Please select competitors to analyze');
      return;
    }
    
    setIsAnalyzing(true);
    
    try {
      const response = await fetch(`/api/v1/market-research/projects/${projectId}/competitor-analysis`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          competitor_domains: selectedCompetitors,
          analysis_depth: analysisDepth
        })
      });
      
      if (response.ok) {
        const data = await response.json();
        setAnalysisResults(data.analysis);
        await loadLatestAnalysis();
      }
    } catch (error) {
      console.error('Analysis failed:', error);
    } finally {
      setIsAnalyzing(false);
    }
  };
  
  return (
    <div className="competitor-analysis-dashboard">
      <div className="dashboard-header">
        <h2>Competitor Analysis</h2>
        <div className="analysis-controls">
          <select 
            multiple
            value={selectedCompetitors}
            onChange={(e) => setSelectedCompetitors(Array.from(e.target.selectedOptions, option => option.value))}
          >
            {competitors.map(competitor => (
              <option key={competitor.id} value={competitor.domain}>
                {competitor.name || competitor.domain}
              </option>
            ))}
          </select>
          
          <div className="analysis-buttons">
            <button onClick={() => handleStartAnalysis('quick')} disabled={isAnalyzing}>
              Quick Analysis (3 credits each)
            </button>
            <button onClick={() => handleStartAnalysis('standard')} disabled={isAnalyzing}>
              Standard Analysis (8 credits each)
            </button>
            <button onClick={() => handleStartAnalysis('deep')} disabled={isAnalyzing}>
              Deep Analysis (15 credits each)
            </button>
          </div>
        </div>
      </div>
      
      {isAnalyzing && (
        <div className="analysis-progress">
          <div className="progress-indicator">
            <span>Analyzing competitors...</span>
            <div className="spinner"></div>
          </div>
        </div>
      )}
      
      {analysisResults && (
        <div className="analysis-results">
          <CompetitorComparisonTable competitors={analysisResults.competitors} />
          <CompetitiveInsights insights={analysisResults.insights} />
          <CompetitorPerformanceCharts data={analysisResults.competitors} />
        </div>
      )}
      
      <div className="competitor-management">
        <h3>Tracked Competitors</h3>
        <CompetitorsList 
          competitors={competitors}
          onUpdate={loadCompetitors}
        />
      </div>
    </div>
  );
};
```

### 4.2 Market Explorer Interface
```typescript
export const MarketExplorer: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [marketRequest, setMarketRequest] = useState({
    market_topic: '',
    region: 'global'
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [marketReport, setMarketReport] = useState(null);
  
  const regionOptions = [
    { value: 'global', label: 'Global' },
    { value: 'north_america', label: 'North America' },
    { value: 'europe', label: 'Europe' },
    { value: 'asia_pacific', label: 'Asia Pacific' },
    { value: 'latin_america', label: 'Latin America' }
  ];
  
  const handleGenerateReport = async () => {
    if (!marketRequest.market_topic.trim()) {
      alert('Please enter a market topic');
      return;
    }
    
    setIsGenerating(true);
    
    try {
      const response = await fetch(`/api/v1/market-research/projects/${projectId}/market-explorer`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(marketRequest)
      });
      
      if (response.ok) {
        const data = await response.json();
        setMarketReport(data.report);
      }
    } catch (error) {
      console.error('Market report generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };
  
  return (
    <div className="market-explorer">
      <div className="explorer-header">
        <h2>AI Market Explorer</h2>
        <p>Generate comprehensive market analysis reports with AI-powered insights</p>
      </div>
      
      <div className="market-form">
        <div className="form-group">
          <label>Market or Topic</label>
          <input
            type="text"
            value={marketRequest.market_topic}
            onChange={(e) => setMarketRequest({...marketRequest, market_topic: e.target.value})}
            placeholder="e.g., B2B SaaS in North America, E-commerce platforms, Digital Marketing Tools"
          />
        </div>
        
        <div className="form-group">
          <label>Region</label>
          <select
            value={marketRequest.region}
            onChange={(e) => setMarketRequest({...marketRequest, region: e.target.value})}
          >
            {regionOptions.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        
        <button 
          onClick={handleGenerateReport}
          disabled={isGenerating || !marketRequest.market_topic.trim()}
          className="generate-report-btn"
        >
          {isGenerating ? 'Generating Report...' : 'Generate Market Report (8 credits)'}
        </button>
      </div>
      
      {marketReport && (
        <div className="market-report">
          <MarketReportDisplay report={marketReport} />
          <MarketInfographics infographics={marketReport.infographics} />
        </div>
      )}
    </div>
  );
};
```

### 4.3 Competitor Comparison Table
```typescript
interface CompetitorComparisonTableProps {
  competitors: CompetitorAnalysis[];
}

export const CompetitorComparisonTable: React.FC<CompetitorComparisonTableProps> = ({ competitors }) => {
  const [sortBy, setSortBy] = useState('domain');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');
  
  const sortedCompetitors = [...competitors].sort((a, b) => {
    let aValue, bValue;
    
    switch (sortBy) {
      case 'page_speed':
        aValue = a.technical_analysis?.page_speed?.desktop_score || 0;
        bValue = b.technical_analysis?.page_speed?.desktop_score || 0;
        break;
      case 'organic_keywords':
        aValue = a.serp_performance?.estimated_organic_keywords || 0;
        bValue = b.serp_performance?.estimated_organic_keywords || 0;
        break;
      default:
        aValue = a.domain;
        bValue = b.domain;
    }
    
    if (sortOrder === 'asc') {
      return aValue > bValue ? 1 : -1;
    } else {
      return aValue < bValue ? 1 : -1;
    }
  });
  
  const handleSort = (column: string) => {
    if (sortBy === column) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(column);
      setSortOrder('asc');
    }
  };
  
  return (
    <div className="competitor-comparison-table">
      <h3>Competitor Performance Comparison</h3>
      
      <table>
        <thead>
          <tr>
            <th onClick={() => handleSort('domain')}>
              Competitor {sortBy === 'domain' && (sortOrder === 'asc' ? '↑' : '↓')}
            </th>
            <th onClick={() => handleSort('page_speed')}>
              Page Speed {sortBy === 'page_speed' && (sortOrder === 'asc' ? '↑' : '↓')}
            </th>
            <th onClick={() => handleSort('organic_keywords')}>
              Est. Keywords {sortBy === 'organic_keywords' && (sortOrder === 'asc' ? '↑' : '↓')}
            </th>
            <th>Content Strategy</th>
            <th>SERP Features</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {sortedCompetitors.map(competitor => (
            <tr key={competitor.competitor_id}>
              <td className="competitor-domain">
                <a href={`https://${competitor.domain}`} target="_blank" rel="noopener noreferrer">
                  {competitor.domain}
                </a>
              </td>
              
              <td className="page-speed-cell">
                <div className="speed-scores">
                  <span className="desktop-score">
                    D: {competitor.technical_analysis?.page_speed?.desktop_score || 'N/A'}
                  </span>
                  <span className="mobile-score">
                    M: {competitor.technical_analysis?.page_speed?.mobile_score || 'N/A'}
                  </span>
                </div>
              </td>
              
              <td className="keywords-cell">
                {competitor.serp_performance?.estimated_organic_keywords?.toLocaleString() || 'N/A'}
              </td>
              
              <td className="content-strategy-cell">
                <div className="content-info">
                  {competitor.content_analysis?.content_types?.slice(0, 3).map(type => (
                    <span key={type} className="content-type-badge">{type}</span>
                  ))}
                </div>
              </td>
              
              <td className="serp-features-cell">
                <div className="serp-features">
                  {competitor.serp_performance?.serp_features?.slice(0, 3).map(feature => (
                    <span key={feature} className="serp-feature-badge">{feature}</span>
                  ))}
                </div>
              </td>
              
              <td className="actions-cell">
                <button onClick={() => viewDetailedAnalysis(competitor.competitor_id)}>
                  View Details
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
```

## Next Steps
Proceed to **12_REPORTING_SYSTEM.md** for report templates, scheduling, and export functionality implementation.
