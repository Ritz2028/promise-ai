import csv
import io
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.engines.pdf_generator import generate_scorecard_pdf
from app.engines.pipeline import run_analysis_pipeline
from app.models import Analysis, Company, Promise, Report
from app.schemas import AnalysisCreate, AnalysisDetailOut, AnalysisOut, PromiseOut

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _serialize_analysis(a: Analysis, db: Session) -> AnalysisOut:
    company = db.query(Company).filter(Company.id == a.company_id).first()
    base_r = db.query(Report).filter(Report.id == a.baseline_report_id).first()
    out_r = db.query(Report).filter(Report.id == a.outcome_report_id).first()
    return AnalysisOut(
        id=a.id,
        company_id=a.company_id,
        company_name=company.name if company else "",
        company_ticker=company.ticker if company else "",
        company_sector=company.sector if company else "",
        baseline_report_id=a.baseline_report_id,
        outcome_report_id=a.outcome_report_id,
        baseline_year=base_r.fiscal_year if base_r else None,
        outcome_year=out_r.fiscal_year if out_r else None,
        baseline_title=base_r.title if base_r else "",
        outcome_title=out_r.title if out_r else "",
        title=a.title,
        status=a.status,
        current_stage=a.current_stage,
        progress=a.progress,
        error_message=a.error_message or "",
        engine_mode=a.engine_mode,
        is_demo=a.is_demo,
        total_promises=a.total_promises,
        kept_count=a.kept_count,
        missed_count=a.missed_count,
        unclear_count=a.unclear_count,
        fulfilment_pct=a.fulfilment_pct,
        summary=a.summary or "",
        metadata_json=a.metadata_json or {},
        created_at=a.created_at,
        completed_at=a.completed_at,
    )


def _run_in_background(analysis_id: int) -> None:
    db = SessionLocal()
    try:
        run_analysis_pipeline(analysis_id, db)
    finally:
        db.close()


@router.get("", response_model=list[AnalysisOut])
def list_analyses(company_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Analysis)
    if company_id is not None:
        q = q.filter(Analysis.company_id == company_id)
    rows = q.order_by(Analysis.created_at.desc()).all()
    return [_serialize_analysis(a, db) for a in rows]


@router.get("/demo", response_model=AnalysisDetailOut)
def get_demo_analysis(db: Session = Depends(get_db)):
    demo = (
        db.query(Analysis)
        .filter(Analysis.is_demo == True, Analysis.status == "completed")
        .order_by(Analysis.id.asc())
        .first()
    )
    if not demo:
        raise HTTPException(status_code=404, detail="Demo analysis not found.")
    return get_analysis(demo.id, db)


@router.post("", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
def create_analysis(
    payload: AnalysisCreate,
    background_tasks: BackgroundTasks,
    sync: bool = False,
    db: Session = Depends(get_db),
):
    company = db.query(Company).filter(Company.id == payload.company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
    base_r = db.query(Report).filter(Report.id == payload.baseline_report_id).first()
    out_r = db.query(Report).filter(Report.id == payload.outcome_report_id).first()
    if not base_r or not out_r:
        raise HTTPException(status_code=404, detail="Baseline or outcome report not found.")
    if base_r.id == out_r.id:
        raise HTTPException(status_code=400, detail="Please select two different annual reports.")

    title = payload.title.strip() or f"FY{base_r.fiscal_year} Commitments vs FY{out_r.fiscal_year} Outcomes"
    analysis = Analysis(
        company_id=company.id,
        baseline_report_id=base_r.id,
        outcome_report_id=out_r.id,
        title=title,
        status="pending",
        current_stage="Queued for analysis",
        progress=5,
        is_demo=False,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    if sync:
        run_analysis_pipeline(analysis.id, db)
        db.refresh(analysis)
    else:
        background_tasks.add_task(_run_in_background, analysis.id)

    return _serialize_analysis(analysis, db)


@router.get("/{analysis_id}", response_model=AnalysisDetailOut)
def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    a = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    base = _serialize_analysis(a, db)
    promises = (
        db.query(Promise)
        .filter(Promise.analysis_id == a.id)
        .order_by(Promise.source_page.asc(), Promise.id.asc())
        .all()
    )
    return AnalysisDetailOut(
        **base.model_dump(),
        promises=[PromiseOut.model_validate(p) for p in promises],
    )


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
    a = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    if a.is_demo:
        raise HTTPException(status_code=400, detail="The built-in demo analysis cannot be deleted.")
    db.delete(a)
    db.commit()
    return None


@router.get("/{analysis_id}/export/csv")
def export_csv(analysis_id: int, db: Session = Depends(get_db)):
    a = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    promises = db.query(Promise).filter(Promise.analysis_id == a.id).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ID", "Category", "Status", "AI Status", "Original Statement", "Target Value",
        "Actual Value", "Deadline", "Baseline Page", "Evidence Page",
        "Extraction Confidence", "Verification Confidence", "Human Flagged", "Explanation",
    ])
    for p in promises:
        writer.writerow([
            p.id, p.category, p.effective_status, p.status, p.original_statement,
            p.target_value, p.actual_value, p.deadline, p.source_page,
            p.evidence_page or "", p.extraction_confidence, p.verification_confidence,
            p.human_flagged, p.explanation,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="promise_ai_analysis_{analysis_id}.csv"'},
    )


@router.get("/{analysis_id}/export/pdf")
def export_pdf(analysis_id: int, db: Session = Depends(get_db)):
    a = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    meta = _serialize_analysis(a, db).model_dump()
    promises = [
        PromiseOut.model_validate(p).model_dump()
        for p in db.query(Promise).filter(Promise.analysis_id == a.id).all()
    ]
    pdf_bytes = generate_scorecard_pdf(meta, promises)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="promise_ai_scorecard_{analysis_id}.pdf"'},
    )
