# Reporting System

## Overview
Comprehensive reporting system with templates, scheduling, and export functionality aligned with sitemap.md specifications.

## 1. Backend Structure (backend/app/api/v1/routers/reports.py)

### 1.1 Reports Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.report_service import ReportService
from app.db.schemas.reports import ReportRequest, ReportScheduleRequest

router = APIRouter(prefix="/reports", tags=["reports"])

@router.post("/projects/{project_id}/generate")
async def generate_report(
    project_id: int,
    report_request: ReportRequest,
    current_user = Depends(get_current_user),
    report_service: ReportService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Reserve credits for report generation
    credit_cost = report_service.calculate_report_cost(report_request)
    reservation_id = await credit_service.reserve_credits(
        current_user.id, credit_cost, "report_generation"
    )
    
    try:
        report = await report_service.generate_report(
            project_id, report_request, reservation_id
        )
        return {"report": report, "credits_used": credit_cost}
    except Exception as e:
        await credit_service.release_reservation(reservation_id)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/projects/{project_id}/reports")
async def get_project_reports(
    project_id: int,
    current_user = Depends(get_current_user),
    report_service: ReportService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    reports = await report_service.get_project_reports(project_id)
    return {"reports": reports}

@router.post("/projects/{project_id}/schedule")
async def schedule_report(
    project_id: int,
    schedule_request: ReportScheduleRequest,
    current_user = Depends(get_current_user),
    report_service: ReportService = Depends()
):
    project = await project_service.get_project(project_id)
    if project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Project not found")
    
    schedule = await report_service.create_report_schedule(
        project_id, schedule_request
    )
    return {"schedule": schedule}

@router.get("/reports/{report_id}/export/{format}")
async def export_report(
    report_id: int,
    format: str,
    current_user = Depends(get_current_user),
    report_service: ReportService = Depends()
):
    report = await report_service.get_report(report_id)
    if not report or report.project.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Report not found")
    
    exported_data = await report_service.export_report(report_id, format)
    
    return Response(
        content=exported_data,
        media_type=f"application/{format}",
        headers={"Content-Disposition": f"attachment; filename=report_{report_id}.{format}"}
    )
```

## 2. Report Service (backend/app/services/report_service.py)

### 2.1 Report Generation Implementation
```python
from app.services.ai_service import AIService
from datetime import datetime, timedelta
import json

class ReportService:
    def __init__(self, db, ai_service: AIService, data_bank_service):
        self.db = db
        self.ai_service = ai_service
        self.data_bank = data_bank_service
    
    async def generate_report(self, project_id: int, request: ReportRequest, reservation_id: str):
        """Generate comprehensive project report"""
        
        # Gather data based on report type
        report_data = await self._gather_report_data(project_id, request)
        
        # Generate report using AI
        report_content = await self._generate_report_content(report_data, request)
        
        # Create visualizations
        charts = await self._generate_report_charts(report_data, request)
        
        # Store report
        report_id = await self._store_report(project_id, report_content, charts, request)
        
        # Commit credits
        credit_cost = self.calculate_report_cost(request)
        await self.credit_service.commit_reservation(reservation_id, credit_cost)
        
        return {
            "report_id": report_id,
            "content": report_content,
            "charts": charts,
            "generated_at": datetime.utcnow()
        }
    
    async def _gather_report_data(self, project_id: int, request: ReportRequest):
        """Gather data for report generation"""
        
        data = {
            "project_info": await self._get_project_info(project_id),
            "timeframe": request.timeframe,
            "report_type": request.report_type
        }
        
        if request.report_type in ["comprehensive", "seo"]:
            data["seo_data"] = await self._get_seo_data(project_id, request.timeframe)
        
        if request.report_type in ["comprehensive", "content"]:
            data["content_data"] = await self._get_content_data(project_id, request.timeframe)
        
        if request.report_type in ["comprehensive", "performance"]:
            data["performance_data"] = await self._get_performance_data(project_id, request.timeframe)
        
        if request.report_type in ["comprehensive", "competitive"]:
            data["competitive_data"] = await self._get_competitive_data(project_id, request.timeframe)
        
        return data
    
    async def _generate_report_content(self, data: dict, request: ReportRequest):
        """Generate report content using AI"""
        
        report_prompt = f"""
        Generate a comprehensive {request.report_type} report for the following project data:
        
        Project: {data['project_info']['name']}
        Domain: {data['project_info']['domain']}
        Timeframe: {data['timeframe']}
        
        Data Summary:
        {json.dumps(data, indent=2)}
        
        Generate a detailed report with:
        1. Executive Summary
        2. Key Metrics & KPIs
        3. Performance Analysis
        4. Insights & Recommendations
        5. Action Items
        6. Trend Analysis
        
        Format as structured JSON with clear sections.
        """
        
        ai_response = await self.ai_service._call_vertex_ai(report_prompt, "text-bison-32k")
        
        return self._parse_report_content(ai_response)
    
    def calculate_report_cost(self, request: ReportRequest) -> float:
        """Calculate credit cost for report generation"""
        
        base_costs = {
            "quick": 2.0,
            "standard": 5.0,
            "comprehensive": 12.0,
            "seo": 6.0,
            "content": 4.0,
            "performance": 8.0,
            "competitive": 10.0
        }
        
        return base_costs.get(request.report_type, 5.0)
```

## 3. Frontend Components (frontend/src/components/reports/)

### 3.1 Report Generator Interface
```typescript
export const ReportGenerator: React.FC<{ projectId: string }> = ({ projectId }) => {
  const [reportConfig, setReportConfig] = useState({
    report_type: 'standard',
    timeframe: '30d',
    sections: []
  });
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedReport, setGeneratedReport] = useState(null);
  
  const reportTypes = [
    { value: 'quick', label: 'Quick Report (2 credits)', description: 'Basic metrics overview' },
    { value: 'standard', label: 'Standard Report (5 credits)', description: 'Comprehensive analysis' },
    { value: 'comprehensive', label: 'Comprehensive Report (12 credits)', description: 'Full detailed report' },
    { value: 'seo', label: 'SEO Report (6 credits)', description: 'SEO-focused analysis' },
    { value: 'content', label: 'Content Report (4 credits)', description: 'Content performance' },
    { value: 'performance', label: 'Performance Report (8 credits)', description: 'Technical performance' },
    { value: 'competitive', label: 'Competitive Report (10 credits)', description: 'Competitor analysis' }
  ];
  
  const timeframeOptions = [
    { value: '7d', label: 'Last 7 days' },
    { value: '30d', label: 'Last 30 days' },
    { value: '90d', label: 'Last 3 months' },
    { value: '6m', label: 'Last 6 months' },
    { value: '1y', label: 'Last year' }
  ];
  
  const handleGenerateReport = async () => {
    setIsGenerating(true);
    
    try {
      const response = await fetch(`/api/v1/reports/projects/${projectId}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(reportConfig)
      });
      
      if (response.ok) {
        const data = await response.json();
        setGeneratedReport(data.report);
      }
    } catch (error) {
      console.error('Report generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };
  
  return (
    <div className="report-generator">
      <div className="generator-header">
        <h2>Generate Report</h2>
        <p>Create comprehensive reports with AI-powered insights</p>
      </div>
      
      <div className="report-config">
        <div className="config-section">
          <h3>Report Type</h3>
          <div className="report-type-grid">
            {reportTypes.map(type => (
              <div 
                key={type.value}
                className={`report-type-card ${reportConfig.report_type === type.value ? 'selected' : ''}`}
                onClick={() => setReportConfig({...reportConfig, report_type: type.value})}
              >
                <h4>{type.label}</h4>
                <p>{type.description}</p>
              </div>
            ))}
          </div>
        </div>
        
        <div className="config-section">
          <h3>Timeframe</h3>
          <select
            value={reportConfig.timeframe}
            onChange={(e) => setReportConfig({...reportConfig, timeframe: e.target.value})}
          >
            {timeframeOptions.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        
        <button 
          onClick={handleGenerateReport}
          disabled={isGenerating}
          className="generate-btn"
        >
          {isGenerating ? 'Generating Report...' : 'Generate Report'}
        </button>
      </div>
      
      {generatedReport && (
        <div className="generated-report">
          <ReportDisplay report={generatedReport} />
          <ReportExportOptions reportId={generatedReport.report_id} />
        </div>
      )}
    </div>
  );
};
```

### 3.2 Report Display Component
```typescript
interface ReportDisplayProps {
  report: GeneratedReport;
}

export const ReportDisplay: React.FC<ReportDisplayProps> = ({ report }) => {
  const [activeSection, setActiveSection] = useState('summary');
  
  const sections = [
    { id: 'summary', label: 'Executive Summary', icon: '📊' },
    { id: 'metrics', label: 'Key Metrics', icon: '📈' },
    { id: 'performance', label: 'Performance', icon: '⚡' },
    { id: 'insights', label: 'Insights', icon: '💡' },
    { id: 'recommendations', label: 'Recommendations', icon: '🎯' },
    { id: 'trends', label: 'Trends', icon: '📉' }
  ];
  
  return (
    <div className="report-display">
      <div className="report-header">
        <h2>{report.content.title}</h2>
        <div className="report-meta">
          <span>Generated: {new Date(report.generated_at).toLocaleDateString()}</span>
          <span>Type: {report.content.report_type}</span>
          <span>Timeframe: {report.content.timeframe}</span>
        </div>
      </div>
      
      <div className="report-navigation">
        {sections.map(section => (
          <button
            key={section.id}
            className={`nav-button ${activeSection === section.id ? 'active' : ''}`}
            onClick={() => setActiveSection(section.id)}
          >
            <span className="icon">{section.icon}</span>
            {section.label}
          </button>
        ))}
      </div>
      
      <div className="report-content">
        {activeSection === 'summary' && (
          <div className="executive-summary">
            <h3>Executive Summary</h3>
            <div className="summary-content">
              {report.content.executive_summary}
            </div>
          </div>
        )}
        
        {activeSection === 'metrics' && (
          <div className="key-metrics">
            <h3>Key Metrics & KPIs</h3>
            <div className="metrics-grid">
              {report.content.key_metrics?.map((metric, index) => (
                <div key={index} className="metric-card">
                  <h4>{metric.name}</h4>
                  <div className="metric-value">{metric.value}</div>
                  <div className="metric-change">
                    <span className={metric.change_direction}>
                      {metric.change_percentage}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {activeSection === 'performance' && (
          <div className="performance-analysis">
            <h3>Performance Analysis</h3>
            <div className="performance-charts">
              {report.charts?.performance_charts?.map((chart, index) => (
                <div key={index} className="chart-container">
                  <h4>{chart.title}</h4>
                  <div className="chart-placeholder">
                    {/* Chart component would go here */}
                    Chart: {chart.type}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {activeSection === 'insights' && (
          <div className="insights-section">
            <h3>Key Insights</h3>
            <div className="insights-list">
              {report.content.insights?.map((insight, index) => (
                <div key={index} className="insight-card">
                  <div className="insight-category">{insight.category}</div>
                  <div className="insight-text">{insight.text}</div>
                  <div className="insight-impact">Impact: {insight.impact_level}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {activeSection === 'recommendations' && (
          <div className="recommendations-section">
            <h3>Recommendations</h3>
            <div className="recommendations-list">
              {report.content.recommendations?.map((rec, index) => (
                <div key={index} className="recommendation-card">
                  <div className="rec-priority">{rec.priority}</div>
                  <div className="rec-title">{rec.title}</div>
                  <div className="rec-description">{rec.description}</div>
                  <div className="rec-effort">Effort: {rec.effort_level}</div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        {activeSection === 'trends' && (
          <div className="trends-analysis">
            <h3>Trend Analysis</h3>
            <div className="trends-content">
              {report.content.trend_analysis}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
```

### 3.3 Report Export Options
```typescript
interface ReportExportOptionsProps {
  reportId: number;
}

export const ReportExportOptions: React.FC<ReportExportOptionsProps> = ({ reportId }) => {
  const [isExporting, setIsExporting] = useState(false);
  const [exportFormat, setExportFormat] = useState('pdf');
  
  const exportFormats = [
    { value: 'pdf', label: 'PDF Document', icon: '📄' },
    { value: 'xlsx', label: 'Excel Spreadsheet', icon: '📊' },
    { value: 'pptx', label: 'PowerPoint Presentation', icon: '📽️' },
    { value: 'json', label: 'JSON Data', icon: '🔧' }
  ];
  
  const handleExport = async () => {
    setIsExporting(true);
    
    try {
      const response = await fetch(`/api/v1/reports/reports/${reportId}/export/${exportFormat}`);
      
      if (response.ok) {
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `report_${reportId}.${exportFormat}`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      }
    } catch (error) {
      console.error('Export failed:', error);
    } finally {
      setIsExporting(false);
    }
  };
  
  return (
    <div className="report-export-options">
      <h3>Export Report</h3>
      
      <div className="export-formats">
        {exportFormats.map(format => (
          <label key={format.value} className="format-option">
            <input
              type="radio"
              name="exportFormat"
              value={format.value}
              checked={exportFormat === format.value}
              onChange={(e) => setExportFormat(e.target.value)}
            />
            <span className="format-label">
              <span className="icon">{format.icon}</span>
              {format.label}
            </span>
          </label>
        ))}
      </div>
      
      <button 
        onClick={handleExport}
        disabled={isExporting}
        className="export-btn"
      >
        {isExporting ? 'Exporting...' : `Export as ${exportFormat.toUpperCase()}`}
      </button>
    </div>
  );
};
```

## Next Steps
Proceed to **13_GLOBAL_AI_ASSISTANT.md** for AI assistant implementation and chat interface.
