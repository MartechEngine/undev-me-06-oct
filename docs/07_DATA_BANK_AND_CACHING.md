# Data Bank and Caching System

## Overview
Complete data bank and caching architecture following the project structure and aligned with sitemap.md specifications for asset management and performance optimization.

### Canonical Params Hash Normalization
Deterministic keying to maximize cache hits and enable single-flight behavior:
- Sort object keys ascending; arrays keep order but trim whitespace elements.
- Trim and lowercase hostnames; normalize URLs (strip trailing slash, default ports).
- Coerce numeric strings to numbers; booleans to true/false; null explicit.
- Remove incidental params (e.g., `timestamp`, `nonce`, `utm_*`, `cache_bust`).
- Canonicalize JSON: no extra spaces, stable key order, UTF-8, LF newlines.
- Hash input as `sha256(base64url(canonical_json))` → 64-char hex.

#### Example (Pseudocode)
```python
def canonicalize(obj):
    if isinstance(obj, dict):
        return {k: canonicalize(obj[k]) for k in sorted(obj.keys())}
    if isinstance(obj, list):
        return [canonicalize(x).strip() if isinstance(x, str) else canonicalize(x) for x in obj]
    if isinstance(obj, str):
        return obj.strip()
    return obj

def normalize_url(u):
    # lowercase host, strip default ports and trailing slash
    ...

def cache_key(params):
    params = drop(params, keys=["timestamp","nonce"], prefixes=["utm_"])
    params = canonicalize(params)
    params = normalize_urls_in(params)
    canonical_json = json_dumps(params, separators=(",", ":"), ensure_ascii=False)
    b64 = base64url(canonical_json.encode("utf-8"))
    return sha256_hex(b64)
```

### Single-Flight & Idempotent Writes
Prevent duplicate upstream calls and ensure write idempotency:
- Single-flight key: `provider:endpoint:params_hash`.
- Database unique constraint on `external_api_jobs.key` while active (`queued|running`).
- Serialize critical sections with Postgres advisory locks on the key hash.
- Inside lock: re-check cache to avoid thundering herd; only one call proceeds.
- Write-through cache: upsert payloads by `(provider, endpoint, params_hash, fetched_at)` and update `last_accessed_at` on conflict.

### Signed URL Policy (Download/API Access)
Guardrails for time-bound access to stored assets:
- TTL required; defaults: 10m (hot), 30m (warm), 2h (cold), 24h (archive).
- Scope by method allowlist (GET/HEAD); enforce `Content-Disposition` for downloads.
- Bind to `project_id` and asset checksum; deny if TTL expired or RBAC fails.
- Minimum TTL 60s; maximum per tier (e.g., archive ≤ 24h) to limit blast radius.
- Log signature issuance with correlation id; rate-limit per project.

Example log (structured):
```json
{
  "ts":"2025-01-01T12:00:00Z",
  "event":"signed_url.issued",
  "project_id":123,
  "asset_checksum":"b9a...",
  "ttl_seconds":600,
  "method":"GET",
  "correlation_id":"f1c9b4...",
  "actor":"user:42"
}
```

## 1. Backend Structure (backend/app/services/data_bank_service.py)

### 1.1 Data Bank Service Implementation
```python
from enum import Enum
from google.cloud import storage
import redis
import json
from datetime import datetime, timedelta

class StorageTier(Enum):
    HOT = "hot"      # Redis - immediate access
    WARM = "warm"    # GCS Standard - frequent access
    COLD = "cold"    # GCS Nearline - monthly access
    ARCHIVE = "archive"  # GCS Coldline - yearly access

class DataBankService:
    def __init__(self, db, redis_client, gcs_client):
        self.db = db
        self.redis = redis_client
        self.gcs = gcs_client
        self.bucket_name = "martech-engine-data-bank"
    
    async def store_asset(self, project_id: int, asset_key: str, data: dict, 
                         asset_type: str, tier: StorageTier = StorageTier.HOT):
        """Store asset in appropriate tier"""
        
        # Calculate TTL based on asset type
        ttl = self._get_ttl_for_asset_type(asset_type)
        expires_at = datetime.utcnow() + ttl
        
        # Store in appropriate tier
        if tier == StorageTier.HOT:
            file_path = await self._store_in_redis(asset_key, data, ttl.total_seconds())
        else:
            file_path = await self._store_in_gcs(asset_key, data, tier)
        
        # Record in database
        await self.db.execute("""
            INSERT INTO data_bank_assets 
            (project_id, asset_key, asset_type, storage_tier, file_path, 
             file_size_bytes, content_hash, expires_at)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (project_id, asset_key) 
            DO UPDATE SET 
                storage_tier = EXCLUDED.storage_tier,
                file_path = EXCLUDED.file_path,
                expires_at = EXCLUDED.expires_at,
                last_accessed_at = NOW()
        """, project_id, asset_key, asset_type, tier.value, file_path,
            len(json.dumps(data)), self._hash_content(data), expires_at)
        
        return asset_key
    
    async def retrieve_asset(self, project_id: int, asset_key: str) -> dict:
        """Retrieve asset with automatic tier promotion"""
        
        # Get asset metadata
        asset = await self.db.fetch_one("""
            SELECT * FROM data_bank_assets 
            WHERE project_id = $1 AND asset_key = $2
        """, project_id, asset_key)
        
        if not asset:
            raise AssetNotFoundError(f"Asset {asset_key} not found")
        
        if asset['expires_at'] < datetime.utcnow():
            await self._cleanup_expired_asset(asset['id'])
            raise AssetExpiredError(f"Asset {asset_key} has expired")
        
        # Retrieve from appropriate tier
        if asset['storage_tier'] == StorageTier.HOT.value:
            data = await self._retrieve_from_redis(asset_key)
        else:
            data = await self._retrieve_from_gcs(asset['file_path'])
            # Promote to hot tier if frequently accessed
            await self._consider_tier_promotion(asset)
        
        # Update access timestamp
        await self.db.execute("""
            UPDATE data_bank_assets 
            SET last_accessed_at = NOW()
            WHERE id = $1
        """, asset['id'])
        
        return data
    
    def _get_ttl_for_asset_type(self, asset_type: str) -> timedelta:
        """Get TTL based on asset type"""
        ttl_config = {
            "crawl_data": timedelta(days=7),
            "serp_results": timedelta(days=3),
            "psi_data": timedelta(days=1),
            "competitor_data": timedelta(days=14),
            "content_analysis": timedelta(days=30),
            "backlink_data": timedelta(days=7)
        }
        return ttl_config.get(asset_type, timedelta(days=1))
    
    async def _store_in_redis(self, key: str, data: dict, ttl_seconds: float) -> str:
        """Store data in Redis hot tier"""
        redis_key = f"asset:{key}"
        await self.redis.setex(redis_key, int(ttl_seconds), json.dumps(data))
        return redis_key
    
    async def _store_in_gcs(self, key: str, data: dict, tier: StorageTier) -> str:
        """Store data in GCS with appropriate storage class"""
        storage_classes = {
            StorageTier.WARM: "STANDARD",
            StorageTier.COLD: "NEARLINE", 
            StorageTier.ARCHIVE: "COLDLINE"
        }
        
        blob_name = f"{tier.value}/{key}.json"
        bucket = self.gcs.bucket(self.bucket_name)
        blob = bucket.blob(blob_name)
        
        blob.upload_from_string(
            json.dumps(data),
            content_type="application/json"
        )
        
        # Set storage class
        blob.storage_class = storage_classes[tier]
        blob.patch()
        
        return blob_name
```

## 2. Cache Management API (backend/app/api/v1/routers/data_bank.py)

### 2.1 Cache Management Endpoints
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.data_bank_service import DataBankService
from app.services.cache_stats_service import CacheStatsService

router = APIRouter(prefix="/data-bank", tags=["data-bank"])

@router.get("/projects/{project_id}/assets")
async def get_project_assets(
    project_id: int,
    tier: Optional[str] = None,
    asset_type: Optional[str] = None,
    current_user = Depends(get_current_user),
    data_bank: DataBankService = Depends()
):
    # Verify project ownership
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    assets = await data_bank.get_project_assets(project_id, tier, asset_type)
    return {"assets": assets}

@router.get("/projects/{project_id}/stats")
async def get_cache_stats(
    project_id: int,
    current_user = Depends(get_current_user),
    stats_service: CacheStatsService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    stats = await stats_service.get_project_cache_stats(project_id)
    return stats

@router.post("/projects/{project_id}/cleanup")
async def cleanup_expired_assets(
    project_id: int,
    current_user = Depends(get_current_user),
    data_bank: DataBankService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    cleaned_count = await data_bank.cleanup_expired_assets(project_id)
    return {"cleaned_assets": cleaned_count}

@router.post("/projects/{project_id}/optimize")
async def optimize_cache_tiers(
    project_id: int,
    current_user = Depends(get_current_user),
    data_bank: DataBankService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    optimization_result = await data_bank.optimize_storage_tiers(project_id)
    return optimization_result
```

## 3. Frontend Components (frontend/src/components/data-bank/)

### 3.1 Cache Dashboard Component
```typescript
interface CacheStats {
  hot_tier_size_gb: number;
  warm_tier_size_gb: number;
  cold_tier_size_gb: number;
  archive_tier_size_gb: number;
  total_assets: number;
  cache_hit_rate: number;
}

export const CacheDashboard: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [stats, setStats] = useState<CacheStats | null>(null);
  const [assets, setAssets] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  useEffect(() => {
    loadCacheData();
    setupRealTimeUpdates();
  }, [projectId]);
  
  const loadCacheData = async () => {
    try {
      const [statsResponse, assetsResponse] = await Promise.all([
        fetch(`/api/v1/data-bank/projects/${projectId}/stats`),
        fetch(`/api/v1/data-bank/projects/${projectId}/assets`)
      ]);
      
      const statsData = await statsResponse.json();
      const assetsData = await assetsResponse.json();
      
      setStats(statsData);
      setAssets(assetsData.assets);
    } catch (error) {
      console.error('Failed to load cache data:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const setupRealTimeUpdates = () => {
    const eventSource = new EventSource(`/api/v1/data-bank/projects/${projectId}/stream`);
    
    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'cache_stats_update') {
        setStats(data.stats);
      } else if (data.type === 'asset_update') {
        setAssets(prev => prev.map(asset => 
          asset.id === data.asset.id ? data.asset : asset
        ));
      }
    };
    
    return () => eventSource.close();
  };
  
  const handleCleanup = async () => {
    try {
      const response = await fetch(`/api/v1/data-bank/projects/${projectId}/cleanup`, {
        method: 'POST'
      });
      const result = await response.json();
      
      // Refresh data after cleanup
      await loadCacheData();
      
      // Show success message
      console.log(`Cleaned up ${result.cleaned_assets} expired assets`);
    } catch (error) {
      console.error('Cleanup failed:', error);
    }
  };
  
  if (isLoading) return <div>Loading cache data...</div>;
  
  return (
    <div className="cache-dashboard">
      <div className="dashboard-header">
        <h2>Data Bank & Cache Management</h2>
        <div className="dashboard-actions">
          <button onClick={handleCleanup}>Clean Up Expired</button>
          <button onClick={() => optimizeCache(projectId)}>Optimize Tiers</button>
        </div>
      </div>
      
      <div className="cache-overview">
        <div className="stats-grid">
          <div className="stat-card">
            <h3>Cache Hit Rate</h3>
            <div className="stat-value">{stats?.cache_hit_rate.toFixed(1)}%</div>
          </div>
          
          <div className="stat-card">
            <h3>Total Assets</h3>
            <div className="stat-value">{stats?.total_assets.toLocaleString()}</div>
          </div>
          
          <div className="stat-card">
            <h3>Hot Tier</h3>
            <div className="stat-value">{stats?.hot_tier_size_gb.toFixed(2)} GB</div>
          </div>
          
          <div className="stat-card">
            <h3>Total Storage</h3>
            <div className="stat-value">
              {(stats?.hot_tier_size_gb + stats?.warm_tier_size_gb + 
                stats?.cold_tier_size_gb + stats?.archive_tier_size_gb).toFixed(2)} GB
            </div>
          </div>
        </div>
        
        <StorageTierChart stats={stats} />
      </div>
      
      <AssetsList assets={assets} onAssetUpdate={loadCacheData} />
    </div>
  );
};
```

### 3.2 Storage Tier Visualization
```typescript
interface StorageTierChartProps {
  stats: CacheStats;
}

export const StorageTierChart: React.FC<StorageTierChartProps> = ({ stats }) => {
  const tiers = [
    { name: 'Hot', size: stats.hot_tier_size_gb, color: '#ef4444' },
    { name: 'Warm', size: stats.warm_tier_size_gb, color: '#f97316' },
    { name: 'Cold', size: stats.cold_tier_size_gb, color: '#3b82f6' },
    { name: 'Archive', size: stats.archive_tier_size_gb, color: '#6b7280' }
  ];
  
  const totalSize = tiers.reduce((sum, tier) => sum + tier.size, 0);
  
  return (
    <div className="storage-tier-chart">
      <h3>Storage Distribution</h3>
      
      <div className="tier-bars">
        {tiers.map(tier => (
          <div key={tier.name} className="tier-bar">
            <div className="tier-info">
              <span className="tier-name">{tier.name}</span>
              <span className="tier-size">{tier.size.toFixed(2)} GB</span>
            </div>
            <div className="tier-progress">
              <div 
                className="tier-fill"
                style={{ 
                  width: `${totalSize > 0 ? (tier.size / totalSize) * 100 : 0}%`,
                  backgroundColor: tier.color
                }}
              />
            </div>
          </div>
        ))}
      </div>
      
      <div className="tier-legend">
        <div className="legend-item">
          <span className="legend-dot hot"></span>
          <span>Hot - Redis (immediate access)</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot warm"></span>
          <span>Warm - GCS Standard (frequent access)</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot cold"></span>
          <span>Cold - GCS Nearline (monthly access)</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot archive"></span>
          <span>Archive - GCS Coldline (yearly access)</span>
        </div>
      </div>
    </div>
  );
};
```

### 3.3 Assets List Component
```typescript
interface AssetsListProps {
  assets: Asset[];
  onAssetUpdate: () => void;
}

export const AssetsList: React.FC<AssetsListProps> = ({ assets, onAssetUpdate }) => {
  const [filter, setFilter] = useState({ tier: '', type: '' });
  const [sortBy, setSortBy] = useState('created_at');
  
  const filteredAssets = assets
    .filter(asset => {
      if (filter.tier && asset.storage_tier !== filter.tier) return false;
      if (filter.type && asset.asset_type !== filter.type) return false;
      return true;
    })
    .sort((a, b) => {
      if (sortBy === 'size') return b.file_size_bytes - a.file_size_bytes;
      if (sortBy === 'accessed') return new Date(b.last_accessed_at) - new Date(a.last_accessed_at);
      return new Date(b.created_at) - new Date(a.created_at);
    });
  
  const getTierColor = (tier: string) => {
    const colors = {
      hot: 'bg-red-100 text-red-800',
      warm: 'bg-orange-100 text-orange-800',
      cold: 'bg-blue-100 text-blue-800',
      archive: 'bg-gray-100 text-gray-800'
    };
    return colors[tier] || 'bg-gray-100 text-gray-800';
  };
  
  const formatFileSize = (bytes: number) => {
    const sizes = ['B', 'KB', 'MB', 'GB'];
    if (bytes === 0) return '0 B';
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${sizes[i]}`;
  };
  
  return (
    <div className="assets-list">
      <div className="list-header">
        <h3>Cached Assets</h3>
        
        <div className="list-controls">
          <select 
            value={filter.tier} 
            onChange={(e) => setFilter({...filter, tier: e.target.value})}
          >
            <option value="">All Tiers</option>
            <option value="hot">Hot</option>
            <option value="warm">Warm</option>
            <option value="cold">Cold</option>
            <option value="archive">Archive</option>
          </select>
          
          <select 
            value={filter.type} 
            onChange={(e) => setFilter({...filter, type: e.target.value})}
          >
            <option value="">All Types</option>
            <option value="crawl_data">Crawl Data</option>
            <option value="serp_results">SERP Results</option>
            <option value="psi_data">PageSpeed Data</option>
            <option value="competitor_data">Competitor Data</option>
          </select>
          
          <select 
            value={sortBy} 
            onChange={(e) => setSortBy(e.target.value)}
          >
            <option value="created_at">Created Date</option>
            <option value="accessed">Last Accessed</option>
            <option value="size">File Size</option>
          </select>
        </div>
      </div>
      
      <div className="assets-table">
        <table>
          <thead>
            <tr>
              <th>Asset Key</th>
              <th>Type</th>
              <th>Tier</th>
              <th>Size</th>
              <th>Last Accessed</th>
              <th>Expires</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredAssets.map(asset => (
              <tr key={asset.id}>
                <td className="asset-key">{asset.asset_key}</td>
                <td>{asset.asset_type}</td>
                <td>
                  <span className={`tier-badge ${getTierColor(asset.storage_tier)}`}>
                    {asset.storage_tier}
                  </span>
                </td>
                <td>{formatFileSize(asset.file_size_bytes)}</td>
                <td>{formatDistanceToNow(new Date(asset.last_accessed_at))}</td>
                <td>{formatDistanceToNow(new Date(asset.expires_at), { addSuffix: true })}</td>
                <td>
                  <button onClick={() => downloadAsset(asset.id)}>Download</button>
                  <button onClick={() => deleteAsset(asset.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
```

## Next Steps
Proceed to **07_SEO_TOOLKIT_FEATURES.md** for SEO toolkit implementation including rank tracking and keyword research.
