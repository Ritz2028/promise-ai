import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.engines.document_processor import (
    DocumentProcessingError,
    extract_pdf,
    validate_pdf_bytes,
)
from app.models import Company, Report
from app.schemas import ReportOut

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _safe_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^a-zA-Z0-9._-]", "_", base)[:120]


@router.get("", response_model=list[ReportOut])
def list_reports(
    company_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Report)
    if company_id is not None:
        q = q.filter(Report.company_id == company_id)
    return q.order_by(Report.fiscal_year.desc(), Report.uploaded_at.desc()).all()


@router.post("/upload", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def upload_report(
    company_id: int = Form(...),
    fiscal_year: int = Form(...),
    title: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    if fiscal_year < 1990 or fiscal_year > 2100:
        raise HTTPException(status_code=400, detail="Fiscal year must be between 1990 and 2100.")

    raw = await file.read()
    try:
        validate_pdf_bytes(raw, file.filename or "report.pdf", max_mb=settings.MAX_UPLOAD_MB)
    except DocumentProcessingError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    safe_name = _safe_filename(file.filename or "report.pdf")
    stored_path = settings.UPLOAD_DIR / f"{uuid.uuid4().hex[:12]}_{safe_name}"
    stored_path.write_bytes(raw)

    try:
        processed = extract_pdf(stored_path, max_mb=settings.MAX_UPLOAD_MB)
    except DocumentProcessingError as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc))

    report = Report(
        company_id=company.id,
        title=title.strip() or f"FY{fiscal_year} Annual Report",
        fiscal_year=fiscal_year,
        filename=safe_name,
        file_path=str(stored_path),
        file_size_bytes=processed.file_size_bytes,
        page_count=processed.page_count,
        used_ocr=processed.used_ocr,
        sha256=processed.sha256,
        is_demo=False,
        extracted_pages=processed.as_json_pages(),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    path = Path(report.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored PDF file is missing.")
    return FileResponse(path, media_type="application/pdf", filename=report.filename)
