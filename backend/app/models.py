from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    organization = Column(String(255), default="")
    hashed_password = Column(String(512), nullable=False)
    role = Column(String(50), default="analyst")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    analyses = relationship("Analysis", back_populates="owner")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True, nullable=False)
    ticker = Column(String(32), default="")
    sector = Column(String(120), default="General")
    description = Column(Text, default="")
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    reports = relationship("Report", back_populates="company", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="company", cascade="all, delete-orphan")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    fiscal_year = Column(Integer, nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size_bytes = Column(Integer, default=0)
    page_count = Column(Integer, default=0)
    used_ocr = Column(Boolean, default=False)
    sha256 = Column(String(64), default="")
    is_demo = Column(Boolean, default=False)
    extracted_pages = Column(JSON, default=list)  # list of {"page": int, "text": str}
    uploaded_at = Column(DateTime, default=utcnow)

    company = relationship("Company", back_populates="reports")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    baseline_report_id = Column(Integer, ForeignKey("reports.id", ondelete="CASCADE"), nullable=False)
    outcome_report_id = Column(Integer, ForeignKey("reports.id", ondelete="CASCADE"), nullable=False)

    title = Column(String(255), nullable=False)
    status = Column(String(40), default="pending", index=True)  # pending, processing, completed, failed
    current_stage = Column(String(120), default="Queued")
    progress = Column(Integer, default=0)
    error_message = Column(Text, default="")

    engine_mode = Column(String(60), default="hybrid")  # gemini_live, precomputed_demo, deterministic_fallback
    is_demo = Column(Boolean, default=False)

    total_promises = Column(Integer, default=0)
    kept_count = Column(Integer, default=0)
    missed_count = Column(Integer, default=0)
    unclear_count = Column(Integer, default=0)
    fulfilment_pct = Column(Float, nullable=True)  # Kept / (Kept + Missed) * 100

    summary = Column(Text, default="")
    metadata_json = Column(JSON, default=dict)

    created_at = Column(DateTime, default=utcnow)
    completed_at = Column(DateTime, nullable=True)

    company = relationship("Company", back_populates="analyses")
    owner = relationship("User", back_populates="analyses")
    baseline_report = relationship("Report", foreign_keys=[baseline_report_id])
    outcome_report = relationship("Report", foreign_keys=[outcome_report_id])
    promises = relationship("Promise", back_populates="analysis", cascade="all, delete-orphan")


class Promise(Base):
    __tablename__ = "promises"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)

    original_statement = Column(Text, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    target_metric = Column(String(255), default="")
    target_value = Column(String(120), default="")
    target_numeric = Column(Float, nullable=True)
    target_unit = Column(String(64), default="")
    baseline_value = Column(String(120), default="")
    baseline_scope = Column(String(255), default="")
    deadline = Column(String(64), default="")
    reporting_year = Column(Integer, nullable=True)
    source_page = Column(Integer, nullable=False)
    extraction_confidence = Column(Float, default=0.8)

    # Verification results
    status = Column(String(20), nullable=False, default="UNCLEAR", index=True)  # KEPT, MISSED, UNCLEAR
    actual_value = Column(String(120), default="")
    actual_numeric = Column(Float, nullable=True)
    actual_unit = Column(String(64), default="")
    actual_scope = Column(String(255), default="")
    evidence_excerpt = Column(Text, default="")
    evidence_page = Column(Integer, nullable=True)
    evidence_report_title = Column(String(255), default="")
    all_evidence_json = Column(JSON, default=list)

    explanation = Column(Text, default="")
    verification_confidence = Column(Float, default=0.75)
    comparison_notes = Column(JSON, default=dict)  # deterministic calc details, deadline/unit/baseline flags

    # Human review
    human_flagged = Column(Boolean, default=False)
    human_override_status = Column(String(20), nullable=True)
    human_notes = Column(Text, default="")
    reviewed_by = Column(String(255), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=utcnow)

    analysis = relationship("Analysis", back_populates="promises")

    @property
    def effective_status(self) -> str:
        return self.human_override_status or self.status
