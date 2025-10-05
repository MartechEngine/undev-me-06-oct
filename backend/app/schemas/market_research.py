from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any
from datetime import datetime
from app.models.market_research import ReportStatus
import enum

class AnalysisDepth(str, enum.Enum):
    quick = "quick"
    standard = "standard"
    deep = "deep"

# Schemas for Market Explorer
class MarketExplorerRequest(BaseModel):
    market_topic: str = Field(..., example="B2B SaaS for project management")
    region: Optional[str] = Field('global', example="North America")

class MarketReportBase(BaseModel):
    market_topic: str
    region: Optional[str]

class MarketReportInDBBase(MarketReportBase):
    id: int
    project_id: int
    created_by_id: int
    status: ReportStatus
    report_content: Optional[Any]
    infographics: Optional[Any]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class MarketReport(MarketReportInDBBase):
    pass

# Schemas for Competitor Analysis
class CompetitorAnalysisRequest(BaseModel):
    competitor_domains: List[str] = Field(..., example=["monday.com", "asana.com"])
    analysis_depth: AnalysisDepth = Field(AnalysisDepth.standard, example="deep")




