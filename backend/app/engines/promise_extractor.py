"""
Promise Extraction Engine for PROMISE.AI.

Extracts concrete, verifiable corporate commitments (revenue, profitability,
store expansion, hiring, manufacturing capacity, carbon emissions, sustainability,
operational efficiency, digital transformation, infrastructure, strategic milestones)
using Gemini structured JSON output, with a high-precision rule-based fallback
when GEMINI_API_KEY is not configured.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, asdict
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)

CATEGORIES = [
    "Revenue Targets",
    "Profitability",
    "Store Expansion",
    "Employee Hiring",
    "Manufacturing Capacity",
    "Carbon Emissions",
    "Sustainability",
    "Operational Efficiency",
    "Digital Transformation",
    "Infrastructure Expansion",
    "Strategic Milestones",
]

COMMITMENT_VERBS = re.compile(
    r"\b("
    r"we aim to|we plan to|we commit to|we committed to|we will|we target|"
    r"our target is to|our goal is to|we expect to|we intend to|we pledge to|"
    r"we are targeting|committed to|on track to|set a target to|aims to|plans to|"
    r"targets achieving|goal of|target of|pledged to"
    r")\b",
    re.IGNORECASE,
)

VAGUE_ASPIRATIONS = re.compile(
    r"\b("
    r"continue to focus|remain committed to excellence|strive to be a leader|"
    r"believe in|explore opportunities|evaluate potential|passionate about|"
    r"dedicated to delivering value|long-term shareholder value"
    r")\b",
    re.IGNORECASE,
)

NUMERIC_TARGET_RE = re.compile(
    r"(\$?\d[\d,]*(?:\.\d+)?\s*(?:billion|million|thousand|bn|mn|%|bps|stores|locations|outlets|"
    r"employees|associates|jobs|staff|hires|tonnes|tons|tco2e|mw|gw|kwh|units|warehouses|"
    r"distribution centers|fulfillment centers|hubs|hours|days|countries|markets|factories|plants)?)",
    re.IGNORECASE,
)

DEADLINE_RE = re.compile(
    r"\b(by\s+(?:end\s+of\s+)?(?:FY\s?20\d{2}|Q[1-4]\s?20\d{2}|20\d{2})|"
    r"in\s+FY\s?20\d{2}|during\s+FY\s?20\d{2}|FY\s?20\d{2}|20\d{2})\b",
    re.IGNORECASE,
)

BASELINE_RE = re.compile(
    r"(?:from|compared to|against|versus|vs\.?|relative to|above|over)\s+(?:a\s+)?(?:FY\s?20\d{2}\s+)?(?:baseline\s+of\s+)?(\$?\d[\d,]*(?:\.\d+)?\s*(?:billion|million|%|stores|employees|tco2e|tonnes|mw)?|FY\s?20\d{2}\s+baseline|FY\s?20\d{2}\s+levels)",
    re.IGNORECASE,
)


@dataclass
class ExtractedPromise:
    original_statement: str
    category: str
    target_metric: str
    target_value: str
    target_numeric: Optional[float]
    target_unit: str
    baseline_value: str
    baseline_scope: str
    deadline: str
    reporting_year: Optional[int]
    source_page: int
    extraction_confidence: float

    def to_dict(self) -> dict:
        return asdict(self)


def _normalize_number(value_str: str) -> tuple[Optional[float], str]:
    """Parse a raw target value string into (numeric_value, canonical_unit)."""
    if not value_str:
        return None, ""
    s = value_str.strip()
    m = re.search(r"(\$)?\s*(-?\d[\d,]*(?:\.\d+)?)\s*([a-zA-Z%]+)?", s)
    if not m:
        return None, ""
    currency = m.group(1) or ""
    num = float(m.group(2).replace(",", ""))
    raw_unit = (m.group(3) or "").lower().strip()

    if raw_unit in ("bn", "billion"):
        return num, f"{currency}B" if currency else "billion"
    if raw_unit in ("mn", "million"):
        return num, f"{currency}M" if currency else "million"
    if raw_unit == "%":
        return num, "%"
    if raw_unit in ("bps", "basis"):
        return num, "bps"
    if currency and not raw_unit:
        return num, currency
    if raw_unit in ("store", "stores", "outlet", "outlets", "location", "locations"):
        return num, "stores"
    if raw_unit in ("employee", "employees", "hire", "hires", "associate", "associates", "job", "jobs", "staff"):
        return num, "employees"
    if raw_unit in ("mw", "megawatt", "megawatts"):
        return num, "MW"
    if raw_unit in ("gw", "gigawatt", "gigawatts"):
        return num, "GW"
    if raw_unit in ("tco2e", "ton", "tons", "tonne", "tonnes"):
        return num, "tonnes"
    if raw_unit in ("hub", "hubs", "warehouse", "warehouses", "center", "centers", "facility", "facilities"):
        return num, "facilities"
    if raw_unit in ("unit", "units"):
        return num, "units"
    return num, raw_unit


def _classify_category(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ("carbon", "emission", "co2", "ghg", "scope 1", "scope 2", "scope 3", "net-zero", "net zero")):
        return "Carbon Emissions"
    if any(k in t for k in ("renewable", "recycl", "packaging", "sustainab", "water", "solar", "waste", "esg", "energy")):
        return "Sustainability"
    if any(k in t for k in ("store", "retail location", "outlet", "flagship", "branch")):
        return "Store Expansion"
    if any(k in t for k in ("revenue", "sales", "turnover", "top-line", "topline")):
        return "Revenue Targets"
    if any(k in t for k in ("margin", "ebitda", "operating income", "net profit", "profitab", "earnings", "gross profit")):
        return "Profitability"
    if any(k in t for k in ("hire", "hiring", "employee", "workforce", "associate", "headcount", "talent", "staff")):
        return "Employee Hiring"
    if any(k in t for k in ("manufactur", "factory", "plant", "production capacity", "assembly")):
        return "Manufacturing Capacity"
    if any(k in t for k in ("fulfillment center", "distribution center", "warehouse", "logistics hub", "infrastructure", "supply chain hub", "ev fleet")):
        return "Infrastructure Expansion"
    if any(k in t for k in ("ai ", "digital", "e-commerce", "ecommerce", "online", "cloud", "app ", "platform", "automation", "checkout")):
        return "Digital Transformation"
    if any(k in t for k in ("inventory", "cost", "efficiency", "shrinkage", "turnover", "productivity", "delivery time", "cycle time")):
        return "Operational Efficiency"
    return "Strategic Milestones"


def _split_sentences(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    # Split on sentence boundaries while keeping decimals and FY acronyms intact.
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"])", clean)
    return [p.strip() for p in parts if len(p.strip()) > 20]


def _extract_with_rules(pages: list[dict], reporting_year: Optional[int]) -> list[ExtractedPromise]:
    results: list[ExtractedPromise] = []
    seen: set[str] = set()

    for page_obj in pages:
        page_num = int(page_obj.get("page", 1))
        text = str(page_obj.get("text", ""))
        for sentence in _split_sentences(text):
            if not COMMITMENT_VERBS.search(sentence):
                continue

            # Exclude pure vague aspirations that lack any numeric target or clear milestone.
            has_number = bool(re.search(r"\d", sentence))
            if VAGUE_ASPIRATIONS.search(sentence) and not has_number:
                continue
            if not has_number and not any(
                w in sentence.lower() for w in ("launch", "achieve", "complete", "deploy", "transition", "open", "establish")
            ):
                continue

            norm_key = re.sub(r"\W+", "", sentence.lower())[:120]
            if norm_key in seen:
                continue
            seen.add(norm_key)

            # Pick the most informative numeric phrase (prefer %, $, stores, employees, B/M)
            candidates = [
                m.group(1).strip()
                for m in NUMERIC_TARGET_RE.finditer(sentence)
                if not re.match(r"^(?:FY\s?)?20\d{2}$", m.group(1).strip(), re.I)
            ]
            target_val = ""
            for c in candidates:
                if any(tok in c.lower() for tok in ("$", "%", "billion", "million", "bn", "mn", "bps", "store", "employee", "ton", "mw", "hub", "center", "warehouse")):
                    target_val = c
                    break
            if not target_val and candidates:
                target_val = candidates[0]

            target_num, target_unit = _normalize_number(target_val)

            dl_match = DEADLINE_RE.search(sentence)
            deadline = dl_match.group(1).strip() if dl_match else ""
            if deadline.lower().startswith("by "):
                deadline = deadline[3:].strip()
            elif deadline.lower().startswith(("in ", "during ")):
                deadline = re.sub(r"^(?:in|during)\s+", "", deadline, flags=re.I).strip()

            base_match = BASELINE_RE.search(sentence)
            baseline = base_match.group(1).strip() if base_match else ""

            category = _classify_category(sentence)
            metric = category
            confidence = 0.88 if (target_val and deadline) else (0.76 if target_val else 0.64)

            results.append(
                ExtractedPromise(
                    original_statement=sentence,
                    category=category,
                    target_metric=metric,
                    target_value=target_val,
                    target_numeric=target_num,
                    target_unit=target_unit,
                    baseline_value=baseline,
                    baseline_scope="Reported scope",
                    deadline=deadline,
                    reporting_year=reporting_year,
                    source_page=page_num,
                    extraction_confidence=confidence,
                )
            )
    return results


def _extract_with_gemini(pages: list[dict], reporting_year: Optional[int]) -> Optional[list[ExtractedPromise]]:
    if not settings.llm_enabled:
        return None
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        # Keep prompt concise and preserve page numbers explicitly.
        formatted_pages = []
        for p in pages:
            txt = str(p.get("text", "")).strip()
            if txt:
                formatted_pages.append(f"--- PAGE {p.get('page', 1)} ---\n{txt[:4000]}")
        joined = "\n\n".join(formatted_pages)[:60000]

        prompt = f"""You are a senior financial analyst auditing corporate annual reports.
Extract every concrete, measurable corporate commitment, target, or promise from the report below.
Exclude vague aspirations, mission statements, and historical commentary.
Allowed categories: {', '.join(CATEGORIES)}.

Return a JSON array of objects with these exact keys:
- original_statement (exact quote from the report)
- category (one of the allowed categories)
- target_metric (concise metric name)
- target_value (e.g. "100 stores", "30%", "$2.4 billion")
- target_numeric (number or null)
- target_unit (canonical unit like "stores", "%", "$B", "employees", "bps", or "")
- baseline_value (e.g. "FY2023 baseline" or "")
- baseline_scope (e.g. "Scope 1 & 2" or "Consolidated")
- deadline (e.g. "FY2025", "2025", or "")
- source_page (integer page number matching --- PAGE N ---)
- extraction_confidence (float 0.0 to 1.0)

REPORT TEXT:
{joined}
"""
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        raw_text = (response.text or "").strip()
        items = json.loads(raw_text)
        if not isinstance(items, list):
            return None

        extracted: list[ExtractedPromise] = []
        for item in items:
            if not isinstance(item, dict) or not item.get("original_statement"):
                continue
            val = str(item.get("target_value", ""))
            num = item.get("target_numeric")
            unit = str(item.get("target_unit", ""))
            if num is None and val:
                num, inferred_unit = _normalize_number(val)
                unit = unit or inferred_unit
            extracted.append(
                ExtractedPromise(
                    original_statement=str(item["original_statement"]).strip(),
                    category=str(item.get("category") or _classify_category(item["original_statement"])),
                    target_metric=str(item.get("target_metric") or "Corporate Commitment"),
                    target_value=val,
                    target_numeric=float(num) if isinstance(num, (int, float)) else None,
                    target_unit=unit,
                    baseline_value=str(item.get("baseline_value", "")),
                    baseline_scope=str(item.get("baseline_scope", "Reported scope")),
                    deadline=str(item.get("deadline", "")),
                    reporting_year=reporting_year,
                    source_page=int(item.get("source_page", 1)),
                    extraction_confidence=float(item.get("extraction_confidence", 0.85)),
                )
            )
        return extracted
    except Exception as exc:
        logger.warning("Gemini promise extraction failed; falling back to rules: %s", exc)
        return None


def extract_promises(
    pages: list[dict],
    reporting_year: Optional[int] = None,
    prefer_llm: bool = True,
) -> tuple[list[ExtractedPromise], str]:
    """
    Extract promises from page-indexed report text.
    Returns (list_of_promises, engine_mode_used).
    """
    if prefer_llm and settings.llm_enabled:
        llm_results = _extract_with_gemini(pages, reporting_year)
        if llm_results:
            return llm_results, "gemini_live"

    rule_results = _extract_with_rules(pages, reporting_year)
    return rule_results, "deterministic_fallback"
