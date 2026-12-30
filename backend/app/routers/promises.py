from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user_optional
from app.database import get_db
from app.engines.verification_engine import calculate_fulfilment_pct
from app.models import Analysis, Promise, User
from app.schemas import PromiseOut, PromiseReviewIn

router = APIRouter(prefix="/api/promises", tags=["promises"])


@router.get("", response_model=list[PromiseOut])
def search_promises(
    analysis_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Promise)
    if analysis_id is not None:
        query = query.filter(Promise.analysis_id == analysis_id)
    if category:
        query = query.filter(Promise.category.ilike(category))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Promise.original_statement.ilike(like))
            | (Promise.evidence_excerpt.ilike(like))
            | (Promise.target_metric.ilike(like))
            | (Promise.category.ilike(like))
        )
    rows = query.order_by(Promise.source_page.asc(), Promise.id.asc()).all()
    if status:
        target = status.upper()
        rows = [r for r in rows if r.effective_status == target]
    return [PromiseOut.model_validate(r) for r in rows]


@router.get("/{promise_id}", response_model=PromiseOut)
def get_promise(promise_id: int, db: Session = Depends(get_db)):
    p = db.query(Promise).filter(Promise.id == promise_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Promise commitment not found.")
    return PromiseOut.model_validate(p)


@router.patch("/{promise_id}/review", response_model=PromiseOut)
def review_promise(
    promise_id: int,
    payload: PromiseReviewIn,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    p = db.query(Promise).filter(Promise.id == promise_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Promise commitment not found.")

    if payload.human_override_status is not None:
        override = payload.human_override_status.upper()
        if override not in {"KEPT", "MISSED", "UNCLEAR"}:
            raise HTTPException(status_code=400, detail="Override status must be KEPT, MISSED, or UNCLEAR.")
        p.human_override_status = override
    else:
        p.human_override_status = None

    p.human_flagged = payload.human_flagged
    p.human_notes = payload.human_notes.strip()
    p.reviewed_by = user.full_name if user else "Guest Analyst"
    p.reviewed_at = datetime.now(timezone.utc)
    db.add(p)
    db.commit()

    # Recompute parent analysis scorecard using effective statuses.
    analysis = db.query(Analysis).filter(Analysis.id == p.analysis_id).first()
    if analysis:
        all_p = db.query(Promise).filter(Promise.analysis_id == analysis.id).all()
        kept = sum(1 for item in all_p if item.effective_status == "KEPT")
        missed = sum(1 for item in all_p if item.effective_status == "MISSED")
        unclear = sum(1 for item in all_p if item.effective_status == "UNCLEAR")
        analysis.kept_count = kept
        analysis.missed_count = missed
        analysis.unclear_count = unclear
        analysis.total_promises = len(all_p)
        analysis.fulfilment_pct = calculate_fulfilment_pct(kept, missed)
        db.add(analysis)
        db.commit()

    db.refresh(p)
    return PromiseOut.model_validate(p)
