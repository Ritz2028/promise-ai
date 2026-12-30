"""
Promise Verification Engine for PROMISE.AI.

Combines deterministic Python numerical/unit/baseline/deadline comparison
with Gemini semantic reasoning (when GEMINI_API_KEY is configured).
Classifies every commitment as KEPT, MISSED, or UNCLEAR without ever
fabricating evidence or citations.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Optional

from app.config import settings
from app.engines.evidence_retriever import RetrievedEvidence
from app.engines.promise_extractor import ExtractedPromise

logger = logging.getLogger(__name__)

VALID_STATUSES = {"KEPT", "MISSED", "UNCLEAR"}

# Words indicating a reduction/decrease target where lower actual or larger reduction is better.
REDUCTION_KEYWORDS = re.compile(
    r"\b(reduce|reduction|cut|lower|decrease|shrink|decline|drop|down|minimize)\b",
    re.IGNORECASE,
)

# Phrases indicating missed, delayed, revised, or cancelled commitments.
DELAY_KEYWORDS = re.compile(
    r"\b(postpone|postponed|delayed|delay|pushed back|extended|revised|deferred|rescheduled|moved to fy\s?20\d{2}|revised deadline)\b",
    re.IGNORECASE,
)

CONTRADICTION_KEYWORDS = re.compile(
    r"\b(however|nevertheless|although|despite|contradict|restated|discontinued|suspended|unable to|fell short|below target|missed)\b",
    re.IGNORECASE,
)

UNIT_ALIASES = {
    "%": "%",
    "percent": "%",
    "percentage": "%",
    "store": "stores",
    "stores": "stores",
    "outlet": "stores",
    "outlets": "stores",
    "location": "stores",
    "locations": "stores",
    "employee": "employees",
    "employees": "employees",
    "associate": "employees",
    "associates": "employees",
    "hire": "employees",
    "hires": "employees",
    "job": "employees",
    "jobs": "employees",
    "$b": "$B",
    "billion": "$B",
    "$m": "$M",
    "million": "$M",
    "bps": "bps",
    "mw": "MW",
    "gw": "GW",
    "tonne": "tonnes",
    "tonnes": "tonnes",
    "ton": "tonnes",
    "tons": "tonnes",
    "tco2e": "tonnes",
    "facility": "facilities",
    "facilities": "facilities",
    "hub": "facilities",
    "hubs": "facilities",
    "warehouse": "facilities",
    "warehouses": "facilities",
    "center": "facilities",
    "centers": "facilities",
    "unit": "units",
    "units": "units",
}


@dataclass
class VerificationResult:
    status: str  # KEPT | MISSED | UNCLEAR
    actual_value: str
    actual_numeric: Optional[float]
    actual_unit: str
    actual_scope: str
    evidence_excerpt: str
    evidence_page: Optional[int]
    evidence_report_title: str
    explanation: str
    verification_confidence: float
    comparison_notes: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def canonical_unit(unit: str) -> str:
    return UNIT_ALIASES.get(unit.strip().lower(), unit.strip())


def units_compatible(target_unit: str, actual_unit: str) -> bool:
    if not target_unit or not actual_unit:
        return True
    tu = canonical_unit(target_unit)
    au = canonical_unit(actual_unit)
    if tu == au:
        return True
    # Allow $M vs $B conversion elsewhere if both monetary
    if {tu, au} == {"$M", "$B"}:
        return True
    return False


def compare_numerics(
    target_val: float,
    target_unit: str,
    actual_val: float,
    actual_unit: str,
    is_reduction: bool = False,
) -> dict:
    """
    Deterministic numerical comparison with unit normalization ($M <-> $B).
    Returns a structured dict describing comparison outcome.
    """
    tu = canonical_unit(target_unit)
    au = canonical_unit(actual_unit)

    if not units_compatible(tu, au):
        return {
            "comparable": False,
            "reason": f"Incompatible units: target is '{target_unit}' while reported value is '{actual_unit}'.",
            "target_normalized": target_val,
            "actual_normalized": actual_val,
            "delta": None,
            "met_target": None,
        }

    t_norm = target_val
    a_norm = actual_val
    unit_used = tu or au

    # Normalize monetary units to $M for exact comparison
    if {tu, au} == {"$M", "$B"}:
        if tu == "$B":
            t_norm = target_val * 1000.0
        if au == "$B":
            a_norm = actual_val * 1000.0
        unit_used = "$M"

    delta = round(a_norm - t_norm, 4)
    # For both reduction targets ("reduce by 30%" vs "declined by 12%") and growth targets
    # ("open 100 stores" vs "opened 108 stores"), magnitude achieved >= target means KEPT.
    met = a_norm >= t_norm
    return {
        "comparable": True,
        "unit": unit_used,
        "target_normalized": round(t_norm, 4),
        "actual_normalized": round(a_norm, 4),
        "delta": delta,
        "is_reduction": is_reduction,
        "met_target": met,
        "attainment_pct": round((a_norm / t_norm) * 100.0, 2) if t_norm > 0 else None,
    }


def _extract_actual_from_evidence(text: str, target_unit: str) -> tuple[str, Optional[float], str]:
    pattern = re.compile(
        r"(\$)?\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million|bn|mn|%|bps|stores|outlets|locations|"
        r"employees|associates|hires|jobs|mw|gw|tonnes|tons|tco2e|facilities|hubs|warehouses|centers|units)?",
        re.IGNORECASE,
    )
    matches = []
    for m in pattern.finditer(text):
        raw_str = m.group(0).strip()
        num = float(m.group(2).replace(",", ""))
        # Skip plain calendar years
        if not m.group(1) and not m.group(3) and 1990 <= num <= 2045:
            continue
        curr = m.group(1) or ""
        unit = (m.group(3) or "").lower()
        if unit in ("bn", "billion"):
            c_unit = "$B" if curr else "billion"
        elif unit in ("mn", "million"):
            c_unit = "$M" if curr else "million"
        elif unit:
            c_unit = canonical_unit(unit)
        elif curr:
            c_unit = curr
        else:
            c_unit = ""
        matches.append((raw_str, num, c_unit))

    if not matches:
        return "", None, ""

    # Prefer match whose unit matches the target unit.
    t_can = canonical_unit(target_unit)
    for raw_str, num, c_unit in matches:
        if t_can and units_compatible(t_can, c_unit):
            return raw_str, num, c_unit
    return matches[0]


def _verify_with_gemini(
    promise: ExtractedPromise,
    evidence: list[RetrievedEvidence],
) -> Optional[VerificationResult]:
    if not settings.llm_enabled or not evidence:
        return None
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        ev_block = "\n\n".join(
            f"[Evidence #{i+1} | Page {e.page} | Score {e.score:.2f} | Report: {e.report_title}]\n{e.excerpt}"
            for i, e in enumerate(evidence)
        )
        prompt = f"""You are an impartial financial accountability auditor.
Compare the ORIGINAL COMMITMENT against the RETRIEVED EVIDENCE from the newer annual report.
Strict rules:
- Never fabricate facts, numbers, or page citations.
- Check numerical target vs actual value, units, reporting period, baseline, scope, deadline, and contradictions.
- If units or baselines are incompatible, or evidence is insufficient/ambiguous/contradictory, classify as UNCLEAR.
- Only classify as KEPT if evidence clearly confirms the target was met on time and under comparable scope.
- Only classify as MISSED if evidence clearly shows a shortfall or missed deadline under comparable scope.

ORIGINAL COMMITMENT (Page {promise.source_page}):
"{promise.original_statement}"
Target: {promise.target_value} | Baseline: {promise.baseline_value} | Deadline: {promise.deadline}

NEW REPORT EVIDENCE:
{ev_block}

Return JSON object with exact keys:
- status ("KEPT" | "MISSED" | "UNCLEAR")
- actual_value (string, or "")
- actual_numeric (number or null)
- actual_unit (string, or "")
- actual_scope (string, or "")
- evidence_page (integer matching one of the provided pages, or null)
- evidence_excerpt (exact quote from the provided evidence)
- explanation (2-4 sentences citing exact numbers and pages)
- verification_confidence (float 0.0 to 1.0)
- baseline_changed (boolean)
- deadline_changed (boolean)
- units_incompatible (boolean)
- contradictory (boolean)
"""
        resp = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.05,
            ),
        )
        data = json.loads((resp.text or "").strip())
        status = str(data.get("status", "UNCLEAR")).upper()
        if status not in VALID_STATUSES:
            status = "UNCLEAR"
        top = evidence[0]
        return VerificationResult(
            status=status,
            actual_value=str(data.get("actual_value", "")),
            actual_numeric=float(data["actual_numeric"]) if isinstance(data.get("actual_numeric"), (int, float)) else None,
            actual_unit=str(data.get("actual_unit", "")),
            actual_scope=str(data.get("actual_scope", "")),
            evidence_excerpt=str(data.get("evidence_excerpt") or top.excerpt),
            evidence_page=int(data["evidence_page"]) if data.get("evidence_page") else top.page,
            evidence_report_title=top.report_title,
            explanation=str(data.get("explanation", "")),
            verification_confidence=float(data.get("verification_confidence", 0.78)),
            comparison_notes={
                "baseline_changed": bool(data.get("baseline_changed", False)),
                "deadline_changed": bool(data.get("deadline_changed", False)),
                "units_incompatible": bool(data.get("units_incompatible", False)),
                "contradictory": bool(data.get("contradictory", False)),
                "engine": "gemini_live",
            },
        )
    except Exception as exc:
        logger.warning("Gemini verification failed; using deterministic verifier: %s", exc)
        return None


def verify_promise(
    promise: ExtractedPromise,
    evidence: list[RetrievedEvidence],
    prefer_llm: bool = True,
) -> VerificationResult:
    if not evidence:
        return VerificationResult(
            status="UNCLEAR",
            actual_value="",
            actual_numeric=None,
            actual_unit="",
            actual_scope="",
            evidence_excerpt="",
            evidence_page=None,
            evidence_report_title="",
            explanation=(
                "No relevant supporting evidence was located in the newer annual report. "
                "Because PROMISE.AI does not fabricate outcomes, this commitment is classified as UNCLEAR."
            ),
            verification_confidence=0.35,
            comparison_notes={"insufficient_evidence": True, "engine": "deterministic_fallback"},
        )

    if prefer_llm and settings.llm_enabled:
        llm_res = _verify_with_gemini(promise, evidence)
        if llm_res:
            return llm_res

    top = evidence[0]
    combined_text = " ".join(e.excerpt for e in evidence[:2])
    is_reduction = bool(REDUCTION_KEYWORDS.search(promise.original_statement))
    deadline_changed = bool(DELAY_KEYWORDS.search(top.excerpt))
    contradictory = bool(
        re.search(r"\b(contradict|restated|discrepancy)\b", combined_text, re.I)
        or (
            re.search(r"\b(achieved|exceeded|completed|met target)\b", combined_text, re.I)
            and re.search(r"\b(fell short|missed|below target|not achieved|failed to)\b", combined_text, re.I)
        )
    )
    baseline_changed = bool(
        re.search(r"\b(revised baseline|updated baseline|rebased|new baseline|changed baseline)\b", combined_text, re.I)
    )

    actual_val_str, actual_num, actual_unit = _extract_actual_from_evidence(
        top.excerpt, promise.target_unit
    )

    notes: dict = {
        "engine": "deterministic_fallback",
        "baseline_changed": baseline_changed,
        "deadline_changed": deadline_changed,
        "contradictory": contradictory,
        "units_incompatible": False,
        "retrieval_score": top.score,
    }

    if contradictory:
        return VerificationResult(
            status="UNCLEAR",
            actual_value=actual_val_str,
            actual_numeric=actual_num,
            actual_unit=actual_unit,
            actual_scope="Conflicting disclosures",
            evidence_excerpt=top.excerpt,
            evidence_page=top.page,
            evidence_report_title=top.report_title,
            explanation=(
                f"Contradictory statements were detected across the retrieved disclosures (page {top.page}). "
                "Human review is required before marking this commitment kept or missed."
            ),
            verification_confidence=0.52,
            comparison_notes=notes,
        )

    if baseline_changed:
        return VerificationResult(
            status="UNCLEAR",
            actual_value=actual_val_str,
            actual_numeric=actual_num,
            actual_unit=actual_unit,
            actual_scope="Baseline restated",
            evidence_excerpt=top.excerpt,
            evidence_page=top.page,
            evidence_report_title=top.report_title,
            explanation=(
                f"The newer report indicates a revised or restated baseline (page {top.page}). "
                "Because the baseline is not directly comparable to the original commitment, "
                "it is classified as UNCLEAR."
            ),
            verification_confidence=0.60,
            comparison_notes=notes,
        )

    if promise.target_numeric is not None and actual_num is not None:
        comp = compare_numerics(
            target_val=promise.target_numeric,
            target_unit=promise.target_unit,
            actual_val=actual_num,
            actual_unit=actual_unit,
            is_reduction=is_reduction,
        )
        notes["numeric_comparison"] = comp
        if not comp["comparable"]:
            notes["units_incompatible"] = True
            return VerificationResult(
                status="UNCLEAR",
                actual_value=actual_val_str,
                actual_numeric=actual_num,
                actual_unit=actual_unit,
                actual_scope="Unit mismatch",
                evidence_excerpt=top.excerpt,
                evidence_page=top.page,
                evidence_report_title=top.report_title,
                explanation=(
                    f"Target ({promise.target_value}) and reported outcome ({actual_val_str}, page {top.page}) "
                    f"use incompatible units. {comp['reason']}"
                ),
                verification_confidence=0.58,
                comparison_notes=notes,
            )

        if comp["met_target"] and not deadline_changed:
            return VerificationResult(
                status="KEPT",
                actual_value=actual_val_str,
                actual_numeric=actual_num,
                actual_unit=actual_unit,
                actual_scope="Comparable scope",
                evidence_excerpt=top.excerpt,
                evidence_page=top.page,
                evidence_report_title=top.report_title,
                explanation=(
                    f"The reported outcome of {actual_val_str} (page {top.page}) met or exceeded "
                    f"the original target of {promise.target_value} (page {promise.source_page}) "
                    f"by a variance of {comp['delta']:+} {comp['unit']}."
                ),
                verification_confidence=min(0.95, 0.72 + top.score * 0.25),
                comparison_notes=notes,
            )

        if not comp["met_target"]:
            reason = (
                f"The reported outcome of {actual_val_str} (page {top.page}) fell short of "
                f"the original target of {promise.target_value} (page {promise.source_page}) "
                f"by {abs(comp['delta'])} {comp['unit']}."
            )
            if deadline_changed:
                reason += " Additionally, the original deadline appears to have been pushed back or revised."
            return VerificationResult(
                status="MISSED",
                actual_value=actual_val_str,
                actual_numeric=actual_num,
                actual_unit=actual_unit,
                actual_scope="Comparable scope",
                evidence_excerpt=top.excerpt,
                evidence_page=top.page,
                evidence_report_title=top.report_title,
                explanation=reason,
                verification_confidence=min(0.94, 0.70 + top.score * 0.25),
                comparison_notes=notes,
            )

    if deadline_changed:
        return VerificationResult(
            status="MISSED",
            actual_value=actual_val_str,
            actual_numeric=actual_num,
            actual_unit=actual_unit,
            actual_scope="Deadline revised",
            evidence_excerpt=top.excerpt,
            evidence_page=top.page,
            evidence_report_title=top.report_title,
            explanation=(
                f"Evidence on page {top.page} indicates the target deadline was deferred or revised "
                "beyond the original commitment period."
            ),
            verification_confidence=0.72,
            comparison_notes=notes,
        )

    return VerificationResult(
        status="UNCLEAR",
        actual_value=actual_val_str,
        actual_numeric=actual_num,
        actual_unit=actual_unit,
        actual_scope="Insufficient quantitative match",
        evidence_excerpt=top.excerpt,
        evidence_page=top.page,
        evidence_report_title=top.report_title,
        explanation=(
            f"A potentially relevant passage was found on page {top.page}, but it does not contain "
            "sufficient comparable quantitative evidence to conclusively classify the promise as KEPT or MISSED."
        ),
        verification_confidence=0.50,
        comparison_notes=notes,
    )


def calculate_fulfilment_pct(kept: int, missed: int) -> Optional[float]:
    """
    Fulfilment percentage = Kept / (Kept + Missed) * 100.
    Excludes UNCLEAR commitments from the denominator.
    """
    denom = kept + missed
    if denom == 0:
        return None
    return round((kept / denom) * 100.0, 1)
