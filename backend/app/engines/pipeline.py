"""
End-to-end Analysis Pipeline Orchestrator for PROMISE.AI.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.engines.document_processor import extract_pdf
from app.engines.evidence_retriever import build_evidence_index
from app.engines.promise_extractor import extract_promises
from app.engines.verification_engine import calculate_fulfilment_pct, verify_promise
from app.models import Analysis, Promise, Report

logger = logging.getLogger(__name__)


def _ensure_extracted(report: Report, db: Session) -> list[dict]:
    if report.extracted_pages:
        return list(report.extracted_pages)
    processed = extract_pdf(report.file_path)
    report.page_count = processed.page_count
    report.used_ocr = processed.used_ocr
    report.extracted_pages = processed.as_json_pages()
    db.add(report)
    db.commit()
    return list(report.extracted_pages)


def run_analysis_pipeline(analysis_id: int, db: Session) -> Analysis:
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise ValueError(f"Analysis {analysis_id} not found")

    try:
        analysis.status = "processing"
        analysis.current_stage = "Extracting text from annual reports"
        analysis.progress = 15
        analysis.error_message = ""
        db.commit()

        baseline = db.query(Report).filter(Report.id == analysis.baseline_report_id).first()
        outcome = db.query(Report).filter(Report.id == analysis.outcome_report_id).first()
        if not baseline or not outcome:
            raise ValueError("Baseline or outcome report record is missing.")

        baseline_pages = _ensure_extracted(baseline, db)
        outcome_pages = _ensure_extracted(outcome, db)

        analysis.current_stage = "Extracting corporate promises & targets"
        analysis.progress = 38
        db.commit()

        extracted, extract_mode = extract_promises(
            baseline_pages, reporting_year=baseline.fiscal_year, prefer_llm=True
        )

        analysis.current_stage = "Building hybrid RAG evidence index"
        analysis.progress = 60
        db.commit()

        index = build_evidence_index(
            outcome_pages,
            report_title=outcome.title,
            collection_name=f"analysis_{analysis.id}_outcome",
        )

        analysis.current_stage = "Verifying commitments against reported evidence"
        analysis.progress = 78
        db.commit()

        # Clear any previous promise rows if re-running.
        db.query(Promise).filter(Promise.analysis_id == analysis.id).delete()

        kept = missed = unclear = 0
        for p in extracted:
            query = f"{p.original_statement} {p.category} {p.target_metric} {p.target_value}"
            evidence = index.retrieve(query, top_k=4, min_score=0.06)
            verdict = verify_promise(p, evidence, prefer_llm=True)

            if verdict.status == "KEPT":
                kept += 1
            elif verdict.status == "MISSED":
                missed += 1
            else:
                unclear += 1

            db.add(
                Promise(
                    analysis_id=analysis.id,
                    original_statement=p.original_statement,
                    category=p.category,
                    target_metric=p.target_metric,
                    target_value=p.target_value,
                    target_numeric=p.target_numeric,
                    target_unit=p.target_unit,
                    baseline_value=p.baseline_value,
                    baseline_scope=p.baseline_scope,
                    deadline=p.deadline,
                    reporting_year=p.reporting_year,
                    source_page=p.source_page,
                    extraction_confidence=p.extraction_confidence,
                    status=verdict.status,
                    actual_value=verdict.actual_value,
                    actual_numeric=verdict.actual_numeric,
                    actual_unit=verdict.actual_unit,
                    actual_scope=verdict.actual_scope,
                    evidence_excerpt=verdict.evidence_excerpt,
                    evidence_page=verdict.evidence_page,
                    evidence_report_title=verdict.evidence_report_title,
                    all_evidence_json=[e.to_dict() for e in evidence],
                    explanation=verdict.explanation,
                    verification_confidence=verdict.verification_confidence,
                    comparison_notes=verdict.comparison_notes,
                )
            )

        total = kept + missed + unclear
        fulf = calculate_fulfilment_pct(kept, missed)
        analysis.total_promises = total
        analysis.kept_count = kept
        analysis.missed_count = missed
        analysis.unclear_count = unclear
        analysis.fulfilment_pct = fulf
        analysis.engine_mode = extract_mode
        analysis.status = "completed"
        analysis.current_stage = "Completed"
        analysis.progress = 100
        analysis.completed_at = datetime.now(timezone.utc)
        analysis.summary = (
            f"Verified {total} corporate commitments from {baseline.title} against {outcome.title}: "
            f"{kept} KEPT, {missed} MISSED, and {unclear} UNCLEAR. "
            + (
                f"Fulfilment rate (excluding UNCLEAR): {fulf:.1f}%."
                if fulf is not None
                else "Insufficient conclusive outcomes to compute fulfilment rate."
            )
        )
        analysis.metadata_json = {
            "baseline_pages": baseline.page_count,
            "outcome_pages": outcome.page_count,
            "engine_mode": extract_mode,
        }
        db.commit()
        db.refresh(analysis)
        return analysis

    except Exception as exc:
        logger.exception("Analysis pipeline failed for analysis %s", analysis_id)
        analysis.status = "failed"
        analysis.current_stage = "Failed"
        analysis.error_message = str(exc)
        db.commit()
        db.refresh(analysis)
        return analysis
