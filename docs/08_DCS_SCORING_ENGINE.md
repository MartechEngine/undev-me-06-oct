# DCS Scoring Engine

> [!WARNING]
> **Deprecation Notice: Outdated Orchestrator Logic**
>
> The scan orchestration logic and API endpoints described in this document (Sections 1 and 2) are outdated and conflict with the canonical architecture.
>
> The single source of truth for the scan lifecycle is the 7-stage state machine detailed in **[06_ORCHESTRATOR_STATE_MACHINE.md](06_ORCHESTRATOR_STATE_MACHINE.md)**. Please refer to that document for the correct implementation. The scoring service logic (Section 3 and onward) remains relevant.

## Overview
Complete DCS (Domain Credibility Score) scoring engine implementation following the project structure and aligned with sitemap.md specifications.

## 1. Backend Structure (backend/app/api/v1/routers/dcs_acs.py)

### 1.1 DCS/ACS Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from app.services.scan_orchestrator import ScanOrchestrator
from app.services.dcs_scoring_service import DCScoringService
from app.services.acs_scoring_service import ACScoringService
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/dcs-acs", tags=["dcs-acs"])

@router.post("/projects/{project_id}/scan")
async def start_site_scan(
    project_id: int,
    scan_type: str,  # 'quick' or 'deep'
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user),
    orchestrator: ScanOrchestrator = Depends()
):
    # Validate project ownership
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Start scan
    scan_id = await orchestrator.start_scan(
        project_id=project_id,
        user_id=current_user.id,
        scan_type=scan_type,
        target_url=f"https://{project.domain}"
    )
    
    return {"scan_id": scan_id, "status": "started"}

@router.get("/scans/{scan_id}")
async def get_scan_status(
    scan_id: str,
    current_user = Depends(get_current_user)
):
    scan = await scan_service.get_scan(scan_id)
    if scan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    return scan

@router.get("/scans/{scan_id}/results")
async def get_scan_results(
    scan_id: str,
    current_user = Depends(get_current_user)
):
    scan = await scan_service.get_scan_with_results(scan_id)
    if scan.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    return {
        "scan": scan,
        "dcs_score": scan.dcs_score,
        "acs_score": scan.acs_score,
        "issues": scan.issues
    }
```

## 2. Scan Orchestration

**Note:** The scan orchestration logic has been consolidated into a single, authoritative document.

For the detailed 7-stage state machine, sub-task management, and robust error handling, please refer to **[06_ORCHESTRATOR_STATE_MACHINE.md](06_ORCHESTRATOR_STATE_MACHINE.md)**.

The `ScanOrchestrator` described in that document is the single source of truth for initiating and managing all scans.

## 3. Declarative Rule Engine for Scoring

The DCS Scoring Engine is built on a declarative, versioned rule engine. This architecture separates the scoring logic (the "what") from the execution code (the "how"), providing several key advantages:

- **Reproducibility**: Scans can be re-scored against the exact version of the rules they were originally run with.
- **Explainability**: Rules, weights, and rationales are defined in human-readable files, making the scoring process transparent.
- **Maintainability**: Scoring logic can be updated by modifying YAML files, without requiring a full application deployment.

### 3.1. Rule Catalog

Scoring rules are defined in a versioned **Rule Catalog**. Each version of the catalog is a collection of YAML files that specify the dimensions, rules, weights, and parameters for scoring.

- **Location**: `backend/app/scoring_catalog/v1/`
- **Versioning**: Each new version of the catalog is placed in a new `vX` directory. The catalog version is recorded with each scan result.

**Example Rule File (`technical.yml`):**

```yaml
# backend/app/scoring_catalog/v1/technical.yml
dimension: Technical SEO
max_score: 100
rules:
  - id: page_speed
    name: Page Speed Performance
    weight: 0.3
    description: "Measures the average PageSpeed Insights performance score for desktop and mobile."
    analyzer: "PageSpeedAnalyzer"
    parameters:
      - { threshold: 90, score: 100, severity: "pass" }
      - { threshold: 50, score: 60, severity: "warning" }
      - { threshold: 0, score: 20, severity: "critical" }

  - id: core_web_vitals
    name: Core Web Vitals Assessment
    weight: 0.25
    description: "Checks if the site passes the Core Web Vitals assessment for LCP, FID, and CLS."
    analyzer: "CoreWebVitalsAnalyzer"
    # ... more rules
```

### 3.2. DCS Scoring Service (backend/app/services/dcs_scoring_service.py)

The `DCScoringService` is responsible for loading the rule catalog, orchestrating the analysis, and calculating the final score.

```python
from typing import Dict, List
import yaml
import os

class RuleLoader:
    def __init__(self, catalog_version: str = "v1"):
        self.catalog_path = os.path.join("backend/app/scoring_catalog", catalog_version)

    def load_rules(self) -> Dict:
        rules = {}
        for filename in os.listdir(self.catalog_path):
            if filename.endswith(".yml"):
                with open(os.path.join(self.catalog_path, filename), 'r') as f:
                    dimension_rules = yaml.safe_load(f)
                    rules[dimension_rules['dimension']] = dimension_rules
        return rules

class DCScoringService:
    def __init__(self, db, catalog_version: str):
        self.db = db
        self.scoring_rules = RuleLoader(catalog_version).load_rules()
        self.analyzers = self._load_analyzers()

    def _load_analyzers(self) -> Dict:
        # In a real implementation, this would dynamically load analyzer classes
        return {
            "PageSpeedAnalyzer": PageSpeedAnalyzer(),
            "CoreWebVitalsAnalyzer": CoreWebVitalsAnalyzer(),
            # ... other analyzers
        }

    async def calculate_dcs_score(self, scan_id: str, scan_data: Dict) -> Dict:
        category_scores = {}
        total_score = 0.0
        issues = []

        for dimension, config in self.scoring_rules.items():
            dimension_score = 0.0
            for rule in config['rules']:
                analyzer = self.analyzers.get(rule['analyzer'])
                if analyzer:
                    # Each analyzer returns a score (0-100) and a list of issues
                    score, rule_issues = analyzer.analyze(scan_data, rule['parameters'])
                    # Apply weight
                    dimension_score += (score / 100) * rule['weight']
                    issues.extend(rule_issues)
            
            # Normalize to dimension's max_score
            normalized_dimension_score = dimension_score * config['max_score']
            category_scores[dimension] = normalized_dimension_score
            total_score += normalized_dimension_score

        # ... (store results in DB) ...

        return {
            "overall_score": total_score,
            "category_scores": category_scores,
            "issues": issues
        }

# --- Analyzers (e.g., backend/app/services/scoring_analyzers.py) ---

class PageSpeedAnalyzer:
    def analyze(self, scan_data: Dict, params: List[Dict]) -> tuple:
        psi_data = scan_data.get("pagespeed", {})
        desktop_score = psi_data.get("desktop", {}).get("performance", 0)
        mobile_score = psi_data.get("mobile", {}).get("performance", 0)
        avg_score = (desktop_score + mobile_score) / 2

        for p in sorted(params, key=lambda x: x['threshold'], reverse=True):
            if avg_score >= p['threshold']:
                # Create issue based on severity
                issue = self._create_issue(p['severity'], avg_score)
                return p['score'], [issue] if issue else []
        return 0.0, []

    def _create_issue(self, severity, score):
        if severity in ["warning", "critical"]:
            return {
                "type": f"page_speed_{severity}",
                "severity": severity,
                "title": "Page speed performance needs improvement",
                "description": f"Average PageSpeed score is {score}/100"
            }
        return None
```

## 4. Frontend Components (frontend/src/components/dcs-acs/)

### 4.1 DCS Score Display Component
```typescript
interface DCSScoreDisplayProps {
  score: {
    overall_score: number;
    max_possible: number;
    category_scores: Record<string, number>;
  };
}

export const DCSScoreDisplay: React.FC<DCSScoreDisplayProps> = ({ score }) => {
  const percentage = (score.overall_score / score.max_possible) * 100;
  
  const getScoreColor = (percentage: number) => {
    if (percentage >= 80) return 'text-green-500';
    if (percentage >= 60) return 'text-yellow-500';
    return 'text-red-500';
  };
  
  const categories = [
    { key: 'technical', label: 'Technical', max: 10 },
    { key: 'content', label: 'Content', max: 10 },
    { key: 'structure', label: 'Structure', max: 8 },
    { key: 'authority', label: 'Authority', max: 7 }
  ];
  
  return (
    <div className="dcs-score-display">
      <div className="overall-score">
        <div className="score-circle">
          <svg className="score-ring" viewBox="0 0 120 120">
            <circle
              cx="60"
              cy="60"
              r="50"
              fill="none"
              stroke="#e5e7eb"
              strokeWidth="8"
            />
            <circle
              cx="60"
              cy="60"
              r="50"
              fill="none"
              stroke="currentColor"
              strokeWidth="8"
              strokeDasharray={`${percentage * 3.14} 314`}
              strokeLinecap="round"
              className={getScoreColor(percentage)}
              transform="rotate(-90 60 60)"
            />
          </svg>
          <div className="score-text">
            <span className={`score-value ${getScoreColor(percentage)}`}>
              {score.overall_score.toFixed(1)}
            </span>
            <span className="score-max">/{score.max_possible}</span>
          </div>
        </div>
        <h3>DCS Score</h3>
      </div>
      
      <div className="category-breakdown">
        {categories.map(category => (
          <div key={category.key} className="category-score">
            <div className="category-header">
              <span className="category-label">{category.label}</span>
              <span className="category-value">
                {(score.category_scores[category.key] || 0).toFixed(1)}/{category.max}
              </span>
            </div>
            <div className="category-bar">
              <div 
                className="category-fill"
                style={{ 
                  width: `${((score.category_scores[category.key] || 0) / category.max) * 100}%` 
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
```

### 4.2 Scan Progress Component
```typescript
export const ScanProgress: React.FC<{ scanId: string }> = ({ scanId }) => {
  const [scan, setScan] = useState(null);
  const [progress, setProgress] = useState(0);
  
  useEffect(() => {
    const eventSource = new EventSource(`/api/v1/dcs-acs/scans/${scanId}/stream`);
    
    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setScan(data.scan);
      setProgress(data.progress);
    };
    
    return () => eventSource.close();
  }, [scanId]);
  
  const getStatusColor = (status: string) => {
    const colors = {
      queued: 'blue',
      running: 'yellow',
      completed: 'green',
      failed: 'red',
      cancelled: 'gray'
    };
    return colors[status] || 'gray';
  };
  
  return (
    <div className="scan-progress">
      <div className="progress-header">
        <h3>Site Scan in Progress</h3>
        <span className={`status-badge ${getStatusColor(scan?.status)}`}>
          {scan?.status}
        </span>
      </div>
      
      <div className="progress-bar">
        <div 
          className="progress-fill"
          style={{ width: `${progress}%` }}
        />
      </div>
      
      <div className="progress-details">
        <span>{progress}% Complete</span>
        {scan?.status === 'running' && (
          <span>Estimated time remaining: {scan.eta_minutes} minutes</span>
        )}
      </div>
    </div>
  );
};
```

## Next Steps
Proceed to **06_DATA_BANK_AND_CACHING.md** for data storage and caching system implementation.
