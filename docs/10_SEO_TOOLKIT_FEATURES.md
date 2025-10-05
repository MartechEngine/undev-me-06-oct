# SEO Toolkit Features

## Overview
Complete SEO toolkit implementation following the project structure and aligned with sitemap.md specifications for rank tracking, keyword research, and site audit features.

## 1. Backend Structure (backend/app/api/v1/routers/seo_toolkit/)

### 1.1 SEO Toolkit Router Structure
```
backend/app/api/v1/routers/seo_toolkit/
├── __init__.py
├── site_audit.py
├── rank_tracker.py
├── keyword_research.py
├── backlinks.py
└── performance.py
```

### 1.2 Rank Tracker Implementation (rank_tracker.py)
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.rank_tracking_service import RankTrackingService
from app.services.keyword_service import KeywordService

router = APIRouter(prefix="/rank-tracker", tags=["rank-tracker"])

@router.post("/projects/{project_id}/keywords")
async def add_tracked_keyword(
    project_id: int,
    keyword_data: KeywordCreateRequest,
    current_user = Depends(get_current_user),
    keyword_service: KeywordService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    keyword = await keyword_service.add_keyword(project_id, keyword_data)
    return {"keyword": keyword}

@router.get("/projects/{project_id}/keywords")
async def get_tracked_keywords(
    project_id: int,
    current_user = Depends(get_current_user),
    keyword_service: KeywordService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    keywords = await keyword_service.get_project_keywords(project_id)
    return {"keywords": keywords}

@router.get("/projects/{project_id}/rankings")
async def get_keyword_rankings(
    project_id: int,
    date_range: Optional[str] = "30d",
    current_user = Depends(get_current_user),
    rank_service: RankTrackingService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    rankings = await rank_service.get_rankings_history(project_id, date_range)
    return {"rankings": rankings}

@router.post("/projects/{project_id}/refresh-rankings")
async def refresh_keyword_rankings(
    project_id: int,
    current_user = Depends(get_current_user),
    rank_service: RankTrackingService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check credits and reserve
    credit_cost = await rank_service.calculate_refresh_cost(project_id)
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "rank_refresh"
    )
    
    # Start refresh task
    task_id = await rank_service.start_rankings_refresh(project_id, reservation_id)
    
    return {"task_id": task_id, "estimated_cost": credit_cost}
```

## 2. Rank Tracking Service (backend/app/services/rank_tracking_service.py)

### 2.1 Rank Tracking Implementation
```python
from app.worker.tasks.rank_tracking_task import refresh_rankings_task
import aiohttp
from datetime import datetime, timedelta

class RankTrackingService:
    def __init__(self, db, data_bank_service):
        self.db = db
        self.data_bank = data_bank_service
        self.serp_api_key = os.getenv("SERP_API_KEY")
    
    async def get_rankings_history(self, project_id: int, date_range: str):
        """Get ranking history for project keywords"""
        days = self._parse_date_range(date_range)
        start_date = datetime.utcnow() - timedelta(days=days)
        
        rankings = await self.db.fetch_all("""
            SELECT tk.keyword, tk.target_url, kr.position, kr.url, 
                   kr.title, kr.ranking_date
            FROM tracked_keywords tk
            JOIN keyword_rankings kr ON tk.id = kr.keyword_id
            WHERE tk.project_id = $1 AND kr.ranking_date >= $2
            ORDER BY tk.keyword, kr.ranking_date DESC
        """, project_id, start_date)
        
        # Group by keyword
        grouped_rankings = {}
        for ranking in rankings:
            keyword = ranking['keyword']
            if keyword not in grouped_rankings:
                grouped_rankings[keyword] = []
            grouped_rankings[keyword].append({
                'position': ranking['position'],
                'url': ranking['url'],
                'title': ranking['title'],
                'date': ranking['ranking_date']
            })
        
        return grouped_rankings
    
    async def start_rankings_refresh(self, project_id: int, reservation_id: str):
        """Start background task to refresh all keyword rankings"""
        keywords = await self.db.fetch_all("""
            SELECT id, keyword, location, device 
            FROM tracked_keywords 
            WHERE project_id = $1 AND is_active = TRUE
        """, project_id)
        
        task_id = refresh_rankings_task.delay(project_id, keywords, reservation_id)
        return str(task_id)
    
    async def fetch_serp_results(self, keyword: str, location: str = "global", device: str = "desktop"):
        """Fetch SERP results from external API"""
        
        # Check cache first
        cache_key = f"serp:{keyword}:{location}:{device}"
        cached_results = await self.data_bank.retrieve_asset_if_exists(cache_key)
        
        if cached_results:
            return cached_results
        
        # Fetch from SERP API
        async with aiohttp.ClientSession() as session:
            params = {
                "api_key": self.serp_api_key,
                "engine": "google",
                "q": keyword,
                "location": location,
                "device": device,
                "num": 100
            }
            
            async with session.get("https://serpapi.com/search", params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Cache results
                    await self.data_bank.store_asset(
                        project_id=0,  # Global cache
                        asset_key=cache_key,
                        data=data,
                        asset_type="serp_results"
                    )
                    
                    return data
                else:
                    raise Exception(f"SERP API error: {response.status}")
    
    async def extract_ranking_position(self, serp_data: dict, target_domain: str):
        """Extract ranking position for target domain from SERP results"""
        organic_results = serp_data.get("organic_results", [])
        
        for idx, result in enumerate(organic_results, 1):
            result_domain = self._extract_domain(result.get("link", ""))
            if result_domain == target_domain:
                return {
                    "position": idx,
                    "url": result.get("link"),
                    "title": result.get("title"),
                    "snippet": result.get("snippet")
                }
        
        return None  # Not found in top 100
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        from urllib.parse import urlparse
        return urlparse(url).netloc.replace("www.", "")
```

## 3. Frontend Components (frontend/src/components/seo-toolkit/)

### 3.1 Rank Tracker Dashboard
```typescript
export const RankTrackerDashboard: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [keywords, setKeywords] = useState([]);
  const [rankings, setRankings] = useState({});
  const [dateRange, setDateRange] = useState('30d');
  const [isRefreshing, setIsRefreshing] = useState(false);
  
  useEffect(() => {
    loadKeywords();
    loadRankings();
  }, [projectId, dateRange]);
  
  const loadKeywords = async () => {
    const response = await fetch(`/api/v1/seo-toolkit/rank-tracker/projects/${projectId}/keywords`);
    const data = await response.json();
    setKeywords(data.keywords);
  };
  
  const loadRankings = async () => {
    const response = await fetch(`/api/v1/seo-toolkit/rank-tracker/projects/${projectId}/rankings?date_range=${dateRange}`);
    const data = await response.json();
    setRankings(data.rankings);
  };
  
  const handleRefreshRankings = async () => {
    setIsRefreshing(true);
    try {
      const response = await fetch(`/api/v1/seo-toolkit/rank-tracker/projects/${projectId}/refresh-rankings`, {
        method: 'POST'
      });
      const data = await response.json();
      
      // Show cost estimate and confirm
      const confirmed = window.confirm(`This will cost ${data.estimated_cost} credits. Continue?`);
      if (confirmed) {
        // Monitor refresh progress
        monitorRefreshProgress(data.task_id);
      }
    } catch (error) {
      console.error('Refresh failed:', error);
    } finally {
      setIsRefreshing(false);
    }
  };
  
  return (
    <div className="rank-tracker-dashboard">
      <div className="dashboard-header">
        <h2>Rank Tracker</h2>
        <div className="header-actions">
          <select value={dateRange} onChange={(e) => setDateRange(e.target.value)}>
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
            <option value="90d">Last 90 days</option>
          </select>
          <button onClick={handleRefreshRankings} disabled={isRefreshing}>
            {isRefreshing ? 'Refreshing...' : 'Refresh Rankings'}
          </button>
          <button onClick={() => setShowAddKeyword(true)}>
            Add Keyword
          </button>
        </div>
      </div>
      
      <div className="rankings-overview">
        <RankingsSummary keywords={keywords} rankings={rankings} />
      </div>
      
      <div className="keywords-table">
        <KeywordsTable 
          keywords={keywords} 
          rankings={rankings}
          onKeywordUpdate={loadKeywords}
        />
      </div>
      
      <div className="rankings-chart">
        <RankingsChart rankings={rankings} dateRange={dateRange} />
      </div>
    </div>
  );
};
```

### 3.2 Keywords Table Component
```typescript
interface KeywordsTableProps {
  keywords: Keyword[];
  rankings: Record<string, RankingData[]>;
  onKeywordUpdate: () => void;
}

export const KeywordsTable: React.FC<KeywordsTableProps> = ({ 
  keywords, rankings, onKeywordUpdate 
}) => {
  const getLatestRanking = (keyword: string) => {
    const keywordRankings = rankings[keyword];
    return keywordRankings?.[0] || null;
  };
  
  const getRankingChange = (keyword: string) => {
    const keywordRankings = rankings[keyword];
    if (!keywordRankings || keywordRankings.length < 2) return null;
    
    const current = keywordRankings[0].position;
    const previous = keywordRankings[1].position;
    
    if (!current || !previous) return null;
    
    return previous - current; // Positive = improvement, negative = decline
  };
  
  const getRankingChangeColor = (change: number | null) => {
    if (change === null) return 'text-gray-500';
    if (change > 0) return 'text-green-500';
    if (change < 0) return 'text-red-500';
    return 'text-gray-500';
  };
  
  return (
    <div className="keywords-table">
      <table>
        <thead>
          <tr>
            <th>Keyword</th>
            <th>Current Position</th>
            <th>Change</th>
            <th>Search Volume</th>
            <th>Difficulty</th>
            <th>URL</th>
            <th>Last Updated</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {keywords.map(keyword => {
            const latestRanking = getLatestRanking(keyword.keyword);
            const change = getRankingChange(keyword.keyword);
            
            return (
              <tr key={keyword.id}>
                <td className="keyword-cell">
                  <span className="keyword-text">{keyword.keyword}</span>
                  {keyword.location !== 'global' && (
                    <span className="location-badge">{keyword.location}</span>
                  )}
                </td>
                
                <td className="position-cell">
                  {latestRanking?.position ? (
                    <span className="position-badge">
                      #{latestRanking.position}
                    </span>
                  ) : (
                    <span className="no-ranking">Not ranked</span>
                  )}
                </td>
                
                <td className={`change-cell ${getRankingChangeColor(change)}`}>
                  {change !== null && (
                    <span className="change-indicator">
                      {change > 0 ? '↑' : change < 0 ? '↓' : '→'} {Math.abs(change)}
                    </span>
                  )}
                </td>
                
                <td>{keyword.search_volume?.toLocaleString() || 'N/A'}</td>
                <td>{keyword.difficulty_score || 'N/A'}</td>
                
                <td className="url-cell">
                  {latestRanking?.url ? (
                    <a href={latestRanking.url} target="_blank" rel="noopener noreferrer">
                      {latestRanking.url.substring(0, 50)}...
                    </a>
                  ) : (
                    keyword.target_url
                  )}
                </td>
                
                <td>
                  {latestRanking?.date ? 
                    formatDistanceToNow(new Date(latestRanking.date), { addSuffix: true }) : 
                    'Never'
                  }
                </td>
                
                <td>
                  <button onClick={() => editKeyword(keyword.id)}>Edit</button>
                  <button onClick={() => deleteKeyword(keyword.id)}>Delete</button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
```

### 3.3 Rankings Chart Component
```typescript
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface RankingsChartProps {
  rankings: Record<string, RankingData[]>;
  dateRange: string;
}

export const RankingsChart: React.FC<RankingsChartProps> = ({ rankings, dateRange }) => {
  const [selectedKeywords, setSelectedKeywords] = useState<string[]>([]);
  
  const prepareChartData = () => {
    const allDates = new Set<string>();
    const keywordData: Record<string, Record<string, number>> = {};
    
    // Collect all dates and keyword data
    Object.entries(rankings).forEach(([keyword, rankingHistory]) => {
      keywordData[keyword] = {};
      rankingHistory.forEach(ranking => {
        const dateStr = ranking.date.split('T')[0];
        allDates.add(dateStr);
        keywordData[keyword][dateStr] = ranking.position;
      });
    });
    
    // Convert to chart format
    const chartData = Array.from(allDates)
      .sort()
      .map(date => {
        const dataPoint: any = { date };
        Object.keys(keywordData).forEach(keyword => {
          dataPoint[keyword] = keywordData[keyword][date] || null;
        });
        return dataPoint;
      });
    
    return chartData;
  };
  
  const chartData = prepareChartData();
  const keywords = Object.keys(rankings);
  const colors = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6'];
  
  return (
    <div className="rankings-chart">
      <div className="chart-header">
        <h3>Rankings Trend</h3>
        <div className="keyword-selector">
          {keywords.map((keyword, index) => (
            <label key={keyword} className="keyword-checkbox">
              <input
                type="checkbox"
                checked={selectedKeywords.includes(keyword) || selectedKeywords.length === 0}
                onChange={(e) => {
                  if (e.target.checked) {
                    setSelectedKeywords([...selectedKeywords, keyword]);
                  } else {
                    setSelectedKeywords(selectedKeywords.filter(k => k !== keyword));
                  }
                }}
              />
              <span style={{ color: colors[index % colors.length] }}>
                {keyword}
              </span>
            </label>
          ))}
        </div>
      </div>
      
      <ResponsiveContainer width="100%" height={400}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="date" />
          <YAxis 
            reversed={true} 
            domain={[1, 100]}
            tickFormatter={(value) => `#${value}`}
          />
          <Tooltip 
            formatter={(value, name) => [`#${value}`, name]}
            labelFormatter={(label) => `Date: ${label}`}
          />
          
          {keywords.map((keyword, index) => {
            const isVisible = selectedKeywords.length === 0 || selectedKeywords.includes(keyword);
            return (
              <Line
                key={keyword}
                type="monotone"
                dataKey={keyword}
                stroke={colors[index % colors.length]}
                strokeWidth={2}
                dot={{ r: 4 }}
                connectNulls={false}
                hide={!isVisible}
              />
            );
          })}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
```

## 4. Keyword Research Service (backend/app/services/keyword_service.py)

### 4.1 Keyword Research Implementation
```python
class KeywordService:
    def __init__(self, db, data_bank_service):
        self.db = db
        self.data_bank = data_bank_service
    
    async def add_keyword(self, project_id: int, keyword_data: KeywordCreateRequest):
        """Add new keyword to track"""
        
        # Check if keyword already exists
        existing = await self.db.fetch_one("""
            SELECT id FROM tracked_keywords 
            WHERE project_id = $1 AND keyword = $2 AND location = $3 AND device = $4
        """, project_id, keyword_data.keyword, keyword_data.location, keyword_data.device)
        
        if existing:
            raise ValueError("Keyword already being tracked")
        
        # Get keyword metrics
        metrics = await self._get_keyword_metrics(keyword_data.keyword)
        
        # Insert keyword
        keyword = await self.db.fetch_one("""
            INSERT INTO tracked_keywords 
            (project_id, keyword, search_volume, difficulty_score, target_url, location, device)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
        """, project_id, keyword_data.keyword, metrics.get('search_volume'), 
            metrics.get('difficulty'), keyword_data.target_url, 
            keyword_data.location, keyword_data.device)
        
        return keyword
    
    async def _get_keyword_metrics(self, keyword: str):
        """Get search volume and difficulty metrics"""
        
        # Check cache first
        cache_key = f"keyword_metrics:{keyword}"
        cached_metrics = await self.data_bank.retrieve_asset_if_exists(cache_key)
        
        if cached_metrics:
            return cached_metrics
        
        # Fetch from keyword research API
        metrics = await self._fetch_keyword_data(keyword)
        
        # Cache for 30 days
        await self.data_bank.store_asset(
            project_id=0,
            asset_key=cache_key,
            data=metrics,
            asset_type="keyword_metrics"
        )
        
        return metrics
```

## Next Steps
Proceed to **11_CONTENT_TOOLKIT.md** for AI Writer Studio and content management implementation.
