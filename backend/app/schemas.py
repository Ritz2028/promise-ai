from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


# Auth
class UserRegister(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    organization: str = ""


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    organization: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# Companies & Reports
class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    ticker: str = ""
    sector: str = "General"
    description: str = ""


class CompanyOut(BaseModel):
    id: int
    name: str
    ticker: str
    sector: str
    description: str
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    id: int
    company_id: int
    title: str
    fiscal_year: int
    filename: str
    file_size_bytes: int
    page_count: int
    used_ocr: bool
    is_demo: bool
    uploaded_at: datetime

    model_config = {"from_attributes": True}


# Promises
class EvidenceItem(BaseModel):
    excerpt: str
    page: int
    report_title: str = ""
    score: float = 0.0
    match_type: str = "semantic"


class PromiseOut(BaseModel):
    id: int
    analysis_id: int
    original_statement: str
    category: str
    target_metric: str
    target_value: str
    target_numeric: Optional[float] = None
    target_unit: str
    baseline_value: str
    baseline_scope: str
    deadline: str
    reporting_year: Optional[int] = None
    source_page: int
    extraction_confidence: float

    status: str
    effective_status: str
    actual_value: str
    actual_numeric: Optional[float] = None
    actual_unit: str
    actual_scope: str
    evidence_excerpt: str
    evidence_page: Optional[int] = None
    evidence_report_title: str
    all_evidence_json: list[dict[str, Any]] = []

    explanation: str
    verification_confidence: float
    comparison_notes: dict[str, Any] = {}

    human_flagged: bool
    human_override_status: Optional[str] = None
    human_notes: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PromiseReviewIn(BaseModel):
    human_flagged: bool = True
    human_override_status: Optional[str] = None  # KEPT | MISSED | UNCLEAR | None
    human_notes: str = ""


# Analysis
class AnalysisCreate(BaseModel):
    company_id: int
    baseline_report_id: int
    outcome_report_id: int
    title: str = ""


class AnalysisOut(BaseModel):
    id: int
    company_id: int
    company_name: str = ""
    company_ticker: str = ""
    company_sector: str = ""
    baseline_report_id: int
    outcome_report_id: int
    baseline_year: Optional[int] = None
    outcome_year: Optional[int] = None
    baseline_title: str = ""
    outcome_title: str = ""
    title: str
    status: str
    current_stage: str
    progress: int
    error_message: str
    engine_mode: str
    is_demo: bool

    total_promises: int
    kept_count: int
    missed_count: int
    unclear_count: int
    fulfilment_pct: Optional[float] = None

    summary: str
    metadata_json: dict[str, Any] = {}
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AnalysisDetailOut(AnalysisOut):
    promises: list[PromiseOut] = []


class DashboardOut(BaseModel):
    companies_analyzed: int
    total_analyses: int
    total_promises: int
    kept_commitments: int
    missed_commitments: int
    unclear_commitments: int
    fulfilment_percentage: Optional[float] = None
    methodology_note: str
    llm_configured: bool
    llm_model: str
    category_breakdown: list[dict[str, Any]]
    recent_analyses: list[AnalysisOut]
    company_scorecards: list[dict[str, Any]]
