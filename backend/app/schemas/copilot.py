from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CopilotQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    intervention_id: Optional[int] = None
    use_gemini: bool = True


class CopilotSummarizeRequest(BaseModel):
    intervention_id: int
    use_gemini: bool = True


class CopilotRecordRef(BaseModel):
    intervention_id: int
    code: str
    title: str
    location: str
    status: str
    verification_status: str
    priority_tier: Optional[str] = None
    priority_score: Optional[int] = None
    detail: str
    evidence_refs: List[str] = Field(default_factory=list)


class CopilotRecommendation(BaseModel):
    action: str
    responsible_roles: List[str]
    requires_human_approval: bool = True
    rationale: str


class CopilotResponse(BaseModel):
    query: str
    intent: str
    role_scope: str
    llm_provider: str
    gemini_used: bool
    gemini_fallback_reason: Optional[str] = None
    verified_database_facts: List[str]
    ai_interpretation: str
    missing_information: List[str]
    recommendations_requiring_human_approval: List[CopilotRecommendation]
    supporting_records: List[CopilotRecordRef]
    confidence_or_uncertainty: str
    responsible_ai_notice: str
    generated_at: datetime


class CopilotDecisionReport(BaseModel):
    generated_at: datetime
    role_scope: str
    is_demo_record: bool
    llm_provider: str
    gemini_used: bool
    road_location: Dict[str, Any]
    intervention_details: Dict[str, Any]
    implementation_verification_status: Dict[str, Any]
    inspection_findings: List[Dict[str, Any]]
    maintenance_history: List[Dict[str, Any]]
    outstanding_issues: List[Dict[str, Any]]
    evidence_references: List[Dict[str, Any]]
    missing_information: List[str]
    suggested_next_actions: List[CopilotRecommendation]
    ai_interpretation: str
    responsible_ai_notice: str
