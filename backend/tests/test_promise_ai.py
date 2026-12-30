"""
Comprehensive test suite for PROMISE.AI backend, engines, and API.

Covers all 10 required verification scenarios plus auth, PDF extraction,
RAG retrieval, CSV/PDF export, and human review overrides.
"""
from __future__ import annotations

import fitz
import pytest
from fastapi.testclient import TestClient

from app.database import init_db, SessionLocal
from app.demo_data import seed_demo_data
from app.engines.document_processor import (
    DocumentProcessingError,
    extract_pdf,
    validate_pdf_bytes,
)
from app.engines.evidence_retriever import RetrievedEvidence, build_evidence_index
from app.engines.promise_extractor import ExtractedPromise, extract_promises
from app.engines.verification_engine import (
    calculate_fulfilment_pct,
    compare_numerics,
    verify_promise,
)
from app.main import app


@pytest.fixture(scope="module")
def client():
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


# --- Scenario 1: Promise fulfilled ---
def test_scenario_1_promise_fulfilled():
    promise = ExtractedPromise(
        original_statement="We aim to open 100 new retail stores by FY2025.",
        category="Store Expansion",
        target_metric="Store openings",
        target_value="100 stores",
        target_numeric=100.0,
        target_unit="stores",
        baseline_value="",
        baseline_scope="North America",
        deadline="FY2025",
        reporting_year=2023,
        source_page=2,
        extraction_confidence=0.95,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="We successfully opened 108 new retail stores during FY2025.",
            page=4,
            report_title="FY2025 Annual Report",
            score=0.91,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "KEPT"
    assert res.evidence_page == 4


# --- Scenario 2: Promise missed ---
def test_scenario_2_promise_missed():
    promise = ExtractedPromise(
        original_statement="We aim to reduce carbon emissions by 30% by FY2025.",
        category="Carbon Emissions",
        target_metric="Carbon emissions reduction",
        target_value="30%",
        target_numeric=30.0,
        target_unit="%",
        baseline_value="FY2023 baseline",
        baseline_scope="Scope 1 & 2",
        deadline="FY2025",
        reporting_year=2023,
        source_page=5,
        extraction_confidence=0.96,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="Emissions declined by 12% compared to the FY2023 baseline.",
            page=6,
            report_title="FY2025 Annual Report",
            score=0.88,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "MISSED"


# --- Scenario 3: Insufficient evidence ---
def test_scenario_3_insufficient_evidence():
    promise = ExtractedPromise(
        original_statement="We aim to electrify 25% of our delivery fleet by FY2025.",
        category="Infrastructure Expansion",
        target_metric="EV fleet share",
        target_value="25%",
        target_numeric=25.0,
        target_unit="%",
        baseline_value="",
        baseline_scope="Last-mile",
        deadline="FY2025",
        reporting_year=2023,
        source_page=6,
        extraction_confidence=0.90,
    )
    res = verify_promise(promise, [], prefer_llm=False)
    assert res.status == "UNCLEAR"
    assert res.evidence_page is None


# --- Scenario 4: Different wording for the same commitment (RAG semantic/keyword retrieval) ---
def test_scenario_4_different_wording_retrieval():
    pages = [
        {"page": 1, "text": "Our executive team focused on disciplined capital allocation and brand equity."},
        {"page": 3, "text": "Digital commerce channels expanded strongly, with online sales generating 34% of total turnover."},
    ]
    index = build_evidence_index(pages, report_title="FY2025 Report")
    hits = index.retrieve("e-commerce digital sales revenue share 32%", top_k=2, min_score=0.05)
    assert len(hits) >= 1
    assert hits[0].page == 3


# --- Scenario 5: Changed deadline ---
def test_scenario_5_changed_deadline():
    promise = ExtractedPromise(
        original_statement="We commit to opening 3 automated fulfillment centers by FY2025.",
        category="Infrastructure Expansion",
        target_metric="Fulfillment centers",
        target_value="3 facilities",
        target_numeric=3.0,
        target_unit="facilities",
        baseline_value="",
        baseline_scope="Regional",
        deadline="FY2025",
        reporting_year=2023,
        source_page=6,
        extraction_confidence=0.92,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="Two facilities opened in FY2025; the third facility deadline was postponed to FY2026.",
            page=7,
            report_title="FY2025 Report",
            score=0.85,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "MISSED"
    assert res.comparison_notes.get("deadline_changed") is True


# --- Scenario 6: Incompatible numerical units ---
def test_scenario_6_incompatible_units():
    comp = compare_numerics(30.0, "%", 15000.0, "tonnes", is_reduction=True)
    assert comp["comparable"] is False

    promise = ExtractedPromise(
        original_statement="We aim to reduce emissions by 30% by FY2025.",
        category="Carbon Emissions",
        target_metric="Emissions",
        target_value="30%",
        target_numeric=30.0,
        target_unit="%",
        baseline_value="",
        baseline_scope="Scope 1",
        deadline="FY2025",
        reporting_year=2023,
        source_page=4,
        extraction_confidence=0.9,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="Absolute emissions reductions totaled 15,000 tonnes during FY2025.",
            page=5,
            report_title="FY2025 Report",
            score=0.82,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "UNCLEAR"
    assert res.comparison_notes.get("units_incompatible") is True


# --- Scenario 7: Changed baseline ---
def test_scenario_7_changed_baseline():
    promise = ExtractedPromise(
        original_statement="We plan to achieve 100% recyclable packaging by FY2025.",
        category="Sustainability",
        target_metric="Recyclable packaging",
        target_value="100%",
        target_numeric=100.0,
        target_unit="%",
        baseline_value="FY2023 definition",
        baseline_scope="Private label",
        deadline="FY2025",
        reporting_year=2023,
        source_page=5,
        extraction_confidence=0.9,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="The team adopted a revised baseline for packaging calculations; prior figures are not comparable.",
            page=5,
            report_title="FY2025 Report",
            score=0.84,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "UNCLEAR"
    assert res.comparison_notes.get("baseline_changed") is True


# --- Scenario 8: Scanned / image-only PDF handling ---
def test_scenario_8_scanned_pdf(tmp_path):
    pdf_path = tmp_path / "scanned.pdf"
    doc = fitz.open()
    doc.new_page(width=612, height=792)  # Blank page with no text layer (simulates scan without OCR)
    doc.save(str(pdf_path))
    doc.close()

    processed = extract_pdf(pdf_path)
    assert processed.page_count == 1
    assert processed.pages[0].char_count == 0
    assert any("scanned" in w.lower() for w in processed.warnings)


# --- Scenario 9: Multiple commitments in one paragraph ---
def test_scenario_9_multiple_commitments_one_paragraph():
    pages = [
        {
            "page": 2,
            "text": (
                "We aim to open 50 new retail stores by FY2025. "
                "We commit to hiring 1,200 new employees by FY2025. "
                "We remain committed to excellence and long-term shareholder value."
            ),
        }
    ]
    promises, mode = extract_promises(pages, reporting_year=2023, prefer_llm=False)
    assert mode == "deterministic_fallback"
    assert len(promises) == 2
    categories = {p.category for p in promises}
    assert "Store Expansion" in categories
    assert "Employee Hiring" in categories


# --- Scenario 10: Contradictory statements ---
def test_scenario_10_contradictory_statements():
    promise = ExtractedPromise(
        original_statement="We target $2.0 billion in revenue by FY2025.",
        category="Revenue Targets",
        target_metric="Revenue",
        target_value="$2.0 billion",
        target_numeric=2.0,
        target_unit="$B",
        baseline_value="",
        baseline_scope="Consolidated",
        deadline="FY2025",
        reporting_year=2023,
        source_page=2,
        extraction_confidence=0.92,
    )
    evidence = [
        RetrievedEvidence(
            excerpt="Management achieved its $2.1 billion target in Q4 preliminary notes, however the audited filing fell short and restated revenue lower.",
            page=8,
            report_title="FY2025 Report",
            score=0.80,
            match_type="hybrid",
        )
    ]
    res = verify_promise(promise, evidence, prefer_llm=False)
    assert res.status == "UNCLEAR"
    assert res.comparison_notes.get("contradictory") is True


# --- Additional unit tests ---
def test_fulfilment_pct_excludes_unclear():
    assert calculate_fulfilment_pct(7, 3) == 70.0
    assert calculate_fulfilment_pct(0, 0) is None


def test_validate_pdf_rejects_non_pdf():
    with pytest.raises(DocumentProcessingError):
        validate_pdf_bytes(b"not a pdf", "malware.exe")
    with pytest.raises(DocumentProcessingError):
        validate_pdf_bytes(b"fake content", "report.pdf")


# --- API integration tests ---
def test_health_and_dashboard(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    d = client.get("/api/dashboard")
    assert d.status_code == 200
    data = d.json()
    assert data["total_promises"] >= 12
    assert data["companies_analyzed"] >= 1
    assert data["fulfilment_percentage"] is not None


def test_demo_analysis_and_exports(client):
    r = client.get("/api/analyses/demo")
    assert r.status_code == 200
    demo = r.json()
    assert demo["is_demo"] is True
    assert demo["company_name"] == "NOVA RETAIL GROUP"
    assert len(demo["promises"]) == 13

    csv_resp = client.get(f"/api/analyses/{demo['id']}/export/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    pdf_resp = client.get(f"/api/analyses/{demo['id']}/export/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")


def test_auth_register_login_me(client):
    email = "pytest.analyst@promise.ai"
    reg = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Test Analyst",
            "organization": "QA Labs",
        },
    )
    assert reg.status_code in (201, 409)

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_human_review_and_restore(client):
    demo = client.get("/api/analyses/demo").json()
    promise_id = demo["promises"][0]["id"]
    orig_status = demo["promises"][0]["status"]

    patch = client.patch(
        f"/api/promises/{promise_id}/review",
        json={
            "human_flagged": True,
            "human_override_status": "MISSED",
            "human_notes": "QA verification override test",
        },
    )
    assert patch.status_code == 200
    assert patch.json()["effective_status"] == "MISSED"

    # Restore original status so demo remains clean.
    restore = client.patch(
        f"/api/promises/{promise_id}/review",
        json={
            "human_flagged": False,
            "human_override_status": None,
            "human_notes": "",
        },
    )
    assert restore.status_code == 200
    assert restore.json()["effective_status"] == orig_status
