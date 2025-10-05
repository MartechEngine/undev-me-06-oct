from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class ACSReadiness(BaseModel):
    schema_coverage: float = Field(..., ge=0.0, le=1.0, description="Proportion of pages with schema coverage")
    llm_txt: bool = Field(..., description="Whether LLM.txt is present")
    author_markup: bool = Field(..., description="Whether author schema is implemented")
    citation_score: str = Field(..., description="Letter-grade style score for citation quality (e.g., A+)")


class ACSOverviewResponse(BaseModel):
    project_id: int = Field(..., description="Project ID")
    acs_score: float = Field(..., ge=0.0, le=5.0, description="Overall ACS score (0.0 - 5.0)")
    readiness: ACSReadiness = Field(..., description="Readiness indicators for ACS")
    updated_at: str = Field(..., description="ISO8601 timestamp")


class ACSRecommendation(BaseModel):
    id: str = Field(..., description="Recommendation identifier")
    title: str = Field(..., description="Recommendation title")
    priority: str = Field(..., description="Priority (low/medium/high)")


class ACSRecommendationsResponse(BaseModel):
    project_id: int = Field(..., description="Project ID")
    recommendations: List[ACSRecommendation] = Field(default_factory=list, description="List of recommendations")
    updated_at: str = Field(..., description="ISO8601 timestamp")
