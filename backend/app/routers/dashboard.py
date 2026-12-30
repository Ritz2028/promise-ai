from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.engines.verification_engine import calculate_fulfilment_pct
from app.models import Analysis, Company, Promise
from app.routers.analyses import _serialize_analysis
from app.schemas import DashboardOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db)):
    completed = (
        db.query(Analysis)
        .filter(Analysis.status == "completed")
        .order_by(Analysis.created_at.desc())
        .all()
    )
    all_analyses = db.query(Analysis).order_by(Analysis.created_at.desc()).limit(10).all()

    company_ids = {a.company_id for a in completed}
    kept = sum(a.kept_count for a in completed)
    missed = sum(a.missed_count for a in completed)
    unclear = sum(a.unclear_count for a in completed)
    total = kept + missed + unclear
    fulf = calculate_fulfilment_pct(kept, missed)

    # Category-wise breakdown across completed analyses
    cat_map: dict[str, dict[str, int]] = defaultdict(
        lambda: {"KEPT": 0, "MISSED": 0, "UNCLEAR": 0, "total": 0}
    )
    if completed:
        completed_ids = [a.id for a in completed]
        promises = db.query(Promise).filter(Promise.analysis_id.in_(completed_ids)).all()
        for p in promises:
            st = p.effective_status
            cat_map[p.category][st] += 1
            cat_map[p.category]["total"] += 1

    category_breakdown = [
        {
            "category": cat,
            "kept": counts["KEPT"],
            "missed": counts["MISSED"],
            "unclear": counts["UNCLEAR"],
            "total": counts["total"],
            "fulfilment_pct": calculate_fulfilment_pct(counts["KEPT"], counts["MISSED"]),
        }
        for cat, counts in sorted(cat_map.items(), key=lambda x: -x[1]["total"])
    ]

    # Company scorecards for multi-company comparison
    company_scorecards = []
    for c in db.query(Company).order_by(Company.is_demo.desc(), Company.name.asc()).all():
        c_analyses = [a for a in completed if a.company_id == c.id]
        if not c_analyses:
            continue
        ck = sum(a.kept_count for a in c_analyses)
        cm = sum(a.missed_count for a in c_analyses)
        cu = sum(a.unclear_count for a in c_analyses)
        company_scorecards.append(
            {
                "company_id": c.id,
                "name": c.name,
                "ticker": c.ticker,
                "sector": c.sector,
                "is_demo": c.is_demo,
                "analyses_count": len(c_analyses),
                "total_promises": ck + cm + cu,
                "kept": ck,
                "missed": cm,
                "unclear": cu,
                "fulfilment_pct": calculate_fulfilment_pct(ck, cm),
            }
        )

    return DashboardOut(
        companies_analyzed=len(company_ids),
        total_analyses=len(completed),
        total_promises=total,
        kept_commitments=kept,
        missed_commitments=missed,
        unclear_commitments=unclear,
        fulfilment_percentage=fulf,
        methodology_note=(
            "Fulfilment percentage = Kept / (Kept + Missed) × 100. "
            "UNCLEAR commitments are excluded from the denominator. "
            "This metric evaluates disclosed commitment execution only and is not a comprehensive rating of overall company quality."
        ),
        llm_configured=settings.llm_enabled,
        llm_model=settings.GEMINI_MODEL if settings.llm_enabled else "not-configured",
        category_breakdown=category_breakdown,
        recent_analyses=[_serialize_analysis(a, db) for a in all_analyses],
        company_scorecards=company_scorecards,
    )
