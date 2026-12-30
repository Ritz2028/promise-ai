"""
Idempotent demo data seeder for PROMISE.AI.

Creates fictional sample company NOVA RETAIL GROUP (plus real FY2023 & FY2025 PDFs)
with 13 pre-verified illustrative corporate commitments, and a default demo analyst user.
All fictional data is explicitly labeled as illustrative (is_demo=True).
"""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import settings
from app.engines.document_processor import extract_pdf
from app.engines.pdf_generator import generate_nova_retail_reports
from app.engines.verification_engine import calculate_fulfilment_pct
from app.models import Analysis, Company, Promise, Report, User


NOVA_PROMISES = [
    {
        "original_statement": "We aim to open 100 new retail stores by FY2025, prioritizing high-growth suburban corridors and smaller-format neighborhood locations.",
        "category": "Store Expansion",
        "target_metric": "New retail store openings",
        "target_value": "100 stores",
        "target_numeric": 100.0,
        "target_unit": "stores",
        "baseline_value": "FY2023 store base",
        "baseline_scope": "North America retail network",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 3,
        "extraction_confidence": 0.96,
        "status": "KEPT",
        "actual_value": "108 stores",
        "actual_numeric": 108.0,
        "actual_unit": "stores",
        "actual_scope": "North America retail network",
        "evidence_excerpt": "We successfully opened 108 new retail stores during FY2025, surpassing our commitment to open 100 new retail stores by FY2025.",
        "evidence_page": 3,
        "explanation": "Reported store openings reached 108 new retail stores in FY2025 (p.3), exceeding the original FY2023 commitment of 100 stores (p.3) by +8 stores (+8.0%).",
        "verification_confidence": 0.97,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "+8 stores", "attainment_pct": 108.0},
    },
    {
        "original_statement": "We aim to grow total annual revenue to $2.4 billion by FY2025 through core comparable-store expansion, private-label growth, and digital channel scaling.",
        "category": "Revenue Targets",
        "target_metric": "Total annual revenue",
        "target_value": "$2.4 billion",
        "target_numeric": 2.4,
        "target_unit": "$B",
        "baseline_value": "$1.85 billion (FY2023)",
        "baseline_scope": "Consolidated GAAP revenue",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 2,
        "extraction_confidence": 0.95,
        "status": "KEPT",
        "actual_value": "$2.46 billion",
        "actual_numeric": 2.46,
        "actual_unit": "$B",
        "actual_scope": "Consolidated GAAP revenue",
        "evidence_excerpt": "Total annual revenue reached $2.46 billion in FY2025, exceeding our $2.4 billion FY2025 target on strong grocery and home-essentials demand.",
        "evidence_page": 2,
        "explanation": "FY2025 consolidated revenue of $2.46B (p.2) exceeded the $2.40B target (p.2) by +$0.06B (+2.5%).",
        "verification_confidence": 0.96,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "+$60M", "attainment_pct": 102.5},
    },
    {
        "original_statement": "We commit to expanding our operating margin by 200 bps relative to our FY2023 baseline of 6.4% by FY2025.",
        "category": "Profitability",
        "target_metric": "Operating margin expansion",
        "target_value": "200 bps",
        "target_numeric": 200.0,
        "target_unit": "bps",
        "baseline_value": "6.4% (FY2023)",
        "baseline_scope": "Consolidated operating margin",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 2,
        "extraction_confidence": 0.94,
        "status": "MISSED",
        "actual_value": "140 bps",
        "actual_numeric": 140.0,
        "actual_unit": "bps",
        "actual_scope": "Consolidated operating margin",
        "evidence_excerpt": "Operating margin improved to 7.8% in FY2025, representing an expansion of 140 bps compared to the FY2023 baseline of 6.4%, falling short of the 200 bps improvement target due to elevated freight and wage costs.",
        "evidence_page": 2,
        "explanation": "Operating margin expanded by +140 bps to 7.8% (p.2), falling 60 bps short of the +200 bps target (p.2) under the same FY2023 baseline of 6.4%.",
        "verification_confidence": 0.95,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "-60 bps", "attainment_pct": 70.0},
    },
    {
        "original_statement": "We plan to remodel 45 existing flagship stores by FY2025 to integrate experiential zones and automated pickup lockers.",
        "category": "Store Expansion",
        "target_metric": "Flagship store remodels",
        "target_value": "45 stores",
        "target_numeric": 45.0,
        "target_unit": "stores",
        "baseline_value": "Existing flagship fleet",
        "baseline_scope": "Flagship stores",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 3,
        "extraction_confidence": 0.91,
        "status": "UNCLEAR",
        "actual_value": "",
        "actual_numeric": None,
        "actual_unit": "stores",
        "actual_scope": "Flagship stores",
        "evidence_excerpt": "Management notes that several remodel timelines shifted during Q3, and the company did not report an audited total count of completed flagship remodels for FY2025.",
        "evidence_page": 3,
        "explanation": "Insufficient quantitative disclosure: FY2025 report (p.3) omits the audited count of completed flagship remodels. Classified as UNCLEAR rather than assuming completion or failure.",
        "verification_confidence": 0.89,
        "comparison_notes": {"engine": "precomputed_demo", "insufficient_evidence": True},
    },
    {
        "original_statement": "We target hiring 2,500 net new permanent employees by FY2025 across retail operations, supply chain, and software engineering.",
        "category": "Employee Hiring",
        "target_metric": "Net new permanent employees",
        "target_value": "2,500 employees",
        "target_numeric": 2500.0,
        "target_unit": "employees",
        "baseline_value": "FY2023 headcount",
        "baseline_scope": "Permanent workforce",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 4,
        "extraction_confidence": 0.94,
        "status": "KEPT",
        "actual_value": "2,640 employees",
        "actual_numeric": 2640.0,
        "actual_unit": "employees",
        "actual_scope": "Permanent workforce",
        "evidence_excerpt": "During FY2025, Nova Retail Group added 2,640 net new permanent employees across retail, logistics, and technology teams, exceeding the 2,500 hiring target.",
        "evidence_page": 4,
        "explanation": "Nova Retail Group added 2,640 net new permanent employees (p.4), beating the 2,500 target (p.4) by +140 employees (+5.6%).",
        "verification_confidence": 0.96,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "+140 employees", "attainment_pct": 105.6},
    },
    {
        "original_statement": "We commit to reducing inventory shrinkage to 1.2% of revenue by FY2025, down from 1.7% in FY2023, through RFID tracking and store-level analytics.",
        "category": "Operational Efficiency",
        "target_metric": "Inventory shrinkage (% of revenue)",
        "target_value": "1.2%",
        "target_numeric": 1.2,
        "target_unit": "%",
        "baseline_value": "1.7% (FY2023)",
        "baseline_scope": "Store inventory loss rate",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 4,
        "extraction_confidence": 0.93,
        "status": "KEPT",
        "actual_value": "1.15%",
        "actual_numeric": 1.15,
        "actual_unit": "%",
        "actual_scope": "Store inventory loss rate",
        "evidence_excerpt": "Inventory shrinkage declined to 1.15% of revenue in FY2025, meeting and outperforming our target of 1.2% following full RFID deployment across high-shrink categories.",
        "evidence_page": 4,
        "explanation": "Lower shrinkage is favorable: FY2025 shrinkage fell to 1.15% of revenue (p.4), beating the <=1.2% ceiling (p.4) by 5 bps.",
        "verification_confidence": 0.94,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "-0.05 pp (favorable)", "attainment_pct": 104.3},
    },
    {
        "original_statement": "We aim to reduce Scope 1 and Scope 2 carbon emissions by 30% by FY2025 compared to our FY2023 baseline of 180,000 tCO2e.",
        "category": "Carbon Emissions",
        "target_metric": "Scope 1 & 2 emissions reduction",
        "target_value": "30%",
        "target_numeric": 30.0,
        "target_unit": "%",
        "baseline_value": "180,000 tCO2e (FY2023)",
        "baseline_scope": "Scope 1 and Scope 2",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 5,
        "extraction_confidence": 0.97,
        "status": "MISSED",
        "actual_value": "12%",
        "actual_numeric": 12.0,
        "actual_unit": "%",
        "actual_scope": "Scope 1 and Scope 2",
        "evidence_excerpt": "Scope 1 and Scope 2 carbon emissions declined by 12% in FY2025 compared to the FY2023 baseline of 180,000 tCO2e, missing our 30% reduction target.",
        "evidence_page": 5,
        "explanation": "Emissions fell by 12% on a comparable FY2023 baseline (180,000 tCO2e, p.5), leaving an 18 percentage-point shortfall versus the 30% reduction promise (p.5).",
        "verification_confidence": 0.97,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "-18.0 pp", "attainment_pct": 40.0},
    },
    {
        "original_statement": "We commit to transitioning 80% of our corporate electricity consumption to renewable energy sources by FY2025.",
        "category": "Sustainability",
        "target_metric": "Renewable electricity share",
        "target_value": "80%",
        "target_numeric": 80.0,
        "target_unit": "%",
        "baseline_value": "FY2023 energy mix",
        "baseline_scope": "Corporate electricity consumption",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 5,
        "extraction_confidence": 0.95,
        "status": "KEPT",
        "actual_value": "84%",
        "actual_numeric": 84.0,
        "actual_unit": "%",
        "actual_scope": "Corporate electricity consumption",
        "evidence_excerpt": "Renewable electricity accounted for 84% of corporate electricity consumption in FY2025, exceeding our 80% target.",
        "evidence_page": 5,
        "explanation": "Renewable electricity reached 84% in FY2025 (p.5), surpassing the 80% commitment (p.5) by +4 percentage points.",
        "verification_confidence": 0.95,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "+4.0 pp", "attainment_pct": 105.0},
    },
    {
        "original_statement": "We plan to achieve 100% recyclable or compostable private-label packaging by FY2025.",
        "category": "Sustainability",
        "target_metric": "Recyclable private-label packaging",
        "target_value": "100%",
        "target_numeric": 100.0,
        "target_unit": "%",
        "baseline_value": "FY2023 packaging definition",
        "baseline_scope": "Private-label packaging",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 5,
        "extraction_confidence": 0.92,
        "status": "UNCLEAR",
        "actual_value": "",
        "actual_numeric": None,
        "actual_unit": "%",
        "actual_scope": "Revised definition (secondary cartons excluded)",
        "evidence_excerpt": "Regarding private-label packaging, our sustainability team adopted a revised baseline and new reporting definition separating rigid plastics from secondary transit cartons. Comparable FY2025 recyclable packaging share under the original FY2023 definition was not disclosed.",
        "evidence_page": 5,
        "explanation": "Baseline & definition changed: FY2025 adopted a revised packaging baseline without disclosing the comparable figure under the FY2023 definition (p.5). Marked UNCLEAR to avoid unfair apples-to-oranges scoring.",
        "verification_confidence": 0.90,
        "comparison_notes": {"engine": "precomputed_demo", "baseline_changed": True},
    },
    {
        "original_statement": "We aim to grow e-commerce share of total revenue to 32% by FY2025, up from 23% in FY2023.",
        "category": "Digital Transformation",
        "target_metric": "E-commerce revenue share",
        "target_value": "32%",
        "target_numeric": 32.0,
        "target_unit": "%",
        "baseline_value": "23% (FY2023)",
        "baseline_scope": "Total revenue",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 6,
        "extraction_confidence": 0.95,
        "status": "KEPT",
        "actual_value": "34.2%",
        "actual_numeric": 34.2,
        "actual_unit": "%",
        "actual_scope": "Total revenue",
        "evidence_excerpt": "E-commerce represented 34.2% of total FY2025 revenue, surpassing our 32% digital revenue share target.",
        "evidence_page": 6,
        "explanation": "Digital sales grew to 34.2% of FY2025 revenue (p.6), exceeding the 32% commitment (p.6) by +2.2 percentage points.",
        "verification_confidence": 0.96,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "+2.2 pp", "attainment_pct": 106.9},
    },
    {
        "original_statement": "We commit to opening 3 new regional automated fulfillment centers by FY2025 to cut average delivery times.",
        "category": "Infrastructure Expansion",
        "target_metric": "Automated fulfillment centers",
        "target_value": "3 facilities",
        "target_numeric": 3.0,
        "target_unit": "facilities",
        "baseline_value": "0 new centers",
        "baseline_scope": "Regional automated network",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 6,
        "extraction_confidence": 0.94,
        "status": "MISSED",
        "actual_value": "2 facilities",
        "actual_numeric": 2.0,
        "actual_unit": "facilities",
        "actual_scope": "Regional automated network",
        "evidence_excerpt": "Two new regional automated fulfillment centers opened on schedule in FY2025. The third facility's commissioning deadline was postponed to FY2026 due to municipal permitting delays.",
        "evidence_page": 6,
        "explanation": "Only 2 of 3 committed automated fulfillment centers opened by FY2025 (p.6); the 3rd facility's deadline was pushed back to FY2026 due to permitting delays.",
        "verification_confidence": 0.94,
        "comparison_notes": {"engine": "precomputed_demo", "deadline_changed": True, "variance": "-1 facility", "attainment_pct": 66.7},
    },
    {
        "original_statement": "We plan to deploy AI-powered demand forecasting across 100% of our active retail stores by FY2025.",
        "category": "Digital Transformation",
        "target_metric": "AI demand forecasting rollout",
        "target_value": "100%",
        "target_numeric": 100.0,
        "target_unit": "%",
        "baseline_value": "Pilot phase (FY2023)",
        "baseline_scope": "Active retail stores",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 6,
        "extraction_confidence": 0.93,
        "status": "KEPT",
        "actual_value": "100%",
        "actual_numeric": 100.0,
        "actual_unit": "%",
        "actual_scope": "Active retail stores",
        "evidence_excerpt": "AI-powered demand forecasting was successfully deployed across 100% of active retail stores as of Q4 FY2025, improving in-stock availability by 2.1 percentage points.",
        "evidence_page": 6,
        "explanation": "Full deployment across 100% of active retail stores was confirmed in Q4 FY2025 (p.6), meeting the commitment on schedule.",
        "verification_confidence": 0.95,
        "comparison_notes": {"engine": "precomputed_demo", "variance": "0 pp (on target)", "attainment_pct": 100.0},
    },
    {
        "original_statement": "We aim to electrify 25% of our last-mile delivery fleet by FY2025.",
        "category": "Infrastructure Expansion",
        "target_metric": "Last-mile EV fleet share",
        "target_value": "25%",
        "target_numeric": 25.0,
        "target_unit": "%",
        "baseline_value": "FY2023 delivery fleet",
        "baseline_scope": "Last-mile vehicles",
        "deadline": "FY2025",
        "reporting_year": 2023,
        "source_page": 6,
        "extraction_confidence": 0.91,
        "status": "UNCLEAR",
        "actual_value": "",
        "actual_numeric": None,
        "actual_unit": "%",
        "actual_scope": "Last-mile vehicles",
        "evidence_excerpt": "Our last-mile electrification pilot remains under engineering evaluation. Final fleet electrification percentage figures were not reported in FY2025 disclosures.",
        "evidence_page": 6,
        "explanation": "No final fleet electrification percentage was disclosed in FY2025 (p.6). Without verifiable numerical evidence, status remains UNCLEAR.",
        "verification_confidence": 0.88,
        "comparison_notes": {"engine": "precomputed_demo", "insufficient_evidence": True},
    },
]


def seed_demo_data(db: Session) -> None:
    # 1. Seed demo analyst user
    demo_email = "demo@promise.ai"
    if not db.query(User).filter(User.email == demo_email).first():
        db.add(
            User(
                email=demo_email,
                full_name="Demo Analyst",
                organization="PROMISE.AI Illustrative Sandbox",
                hashed_password=hash_password("PromiseDemo2026!"),
                role="analyst",
            )
        )
        db.commit()

    # 2. Ensure realistic sample PDFs exist in demo/
    fy2023_pdf, fy2025_pdf = generate_nova_retail_reports(settings.DEMO_DIR)

    # 3. Seed NOVA RETAIL GROUP company, reports, analysis, and 13 commitments
    company = db.query(Company).filter(Company.name == "NOVA RETAIL GROUP").first()
    if not company:
        company = Company(
            name="NOVA RETAIL GROUP",
            ticker="NRG (Demo)",
            sector="Retail & Consumer",
            description="Fictional omnichannel retail group created solely for PROMISE.AI illustrative demonstrations.",
            is_demo=True,
        )
        db.add(company)
        db.commit()
        db.refresh(company)

    existing_analysis = (
        db.query(Analysis)
        .filter(Analysis.company_id == company.id, Analysis.is_demo == True)
        .first()
    )
    if existing_analysis:
        return

    doc_2023 = extract_pdf(fy2023_pdf)
    doc_2025 = extract_pdf(fy2025_pdf)

    report_2023 = Report(
        company_id=company.id,
        title="FY2023 Annual Report",
        fiscal_year=2023,
        filename=fy2023_pdf.name,
        file_path=str(fy2023_pdf),
        file_size_bytes=doc_2023.file_size_bytes,
        page_count=doc_2023.page_count,
        used_ocr=doc_2023.used_ocr,
        sha256=doc_2023.sha256,
        is_demo=True,
        extracted_pages=doc_2023.as_json_pages(),
    )
    report_2025 = Report(
        company_id=company.id,
        title="FY2025 Annual Report",
        fiscal_year=2025,
        filename=fy2025_pdf.name,
        file_path=str(fy2025_pdf),
        file_size_bytes=doc_2025.file_size_bytes,
        page_count=doc_2025.page_count,
        used_ocr=doc_2025.used_ocr,
        sha256=doc_2025.sha256,
        is_demo=True,
        extracted_pages=doc_2025.as_json_pages(),
    )
    db.add_all([report_2023, report_2025])
    db.commit()
    db.refresh(report_2023)
    db.refresh(report_2025)

    kept = sum(1 for p in NOVA_PROMISES if p["status"] == "KEPT")
    missed = sum(1 for p in NOVA_PROMISES if p["status"] == "MISSED")
    unclear = sum(1 for p in NOVA_PROMISES if p["status"] == "UNCLEAR")
    fulf = calculate_fulfilment_pct(kept, missed)

    analysis = Analysis(
        company_id=company.id,
        baseline_report_id=report_2023.id,
        outcome_report_id=report_2025.id,
        title="FY2023 Commitments vs FY2025 Outcomes (Illustrative Demo)",
        status="completed",
        current_stage="Completed",
        progress=100,
        engine_mode="precomputed_demo",
        is_demo=True,
        total_promises=len(NOVA_PROMISES),
        kept_count=kept,
        missed_count=missed,
        unclear_count=unclear,
        fulfilment_pct=fulf,
        summary=(
            f"Precomputed illustrative audit of {len(NOVA_PROMISES)} synthetic commitments from "
            f"NOVA RETAIL GROUP FY2023 Annual Report against FY2025 Annual Report: "
            f"{kept} KEPT, {missed} MISSED, and {unclear} UNCLEAR. "
            f"Fulfilment rate (excluding UNCLEAR): {fulf:.1f}%."
        ),
        metadata_json={
            "illustrative_notice": "Fictional sample company created for demonstration purposes.",
            "baseline_pages": doc_2023.page_count,
            "outcome_pages": doc_2025.page_count,
        },
        completed_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    for item in NOVA_PROMISES:
        db.add(
            Promise(
                analysis_id=analysis.id,
                original_statement=item["original_statement"],
                category=item["category"],
                target_metric=item["target_metric"],
                target_value=item["target_value"],
                target_numeric=item["target_numeric"],
                target_unit=item["target_unit"],
                baseline_value=item["baseline_value"],
                baseline_scope=item["baseline_scope"],
                deadline=item["deadline"],
                reporting_year=item["reporting_year"],
                source_page=item["source_page"],
                extraction_confidence=item["extraction_confidence"],
                status=item["status"],
                actual_value=item["actual_value"],
                actual_numeric=item["actual_numeric"],
                actual_unit=item["actual_unit"],
                actual_scope=item["actual_scope"],
                evidence_excerpt=item["evidence_excerpt"],
                evidence_page=item["evidence_page"],
                evidence_report_title="FY2025 Annual Report",
                all_evidence_json=[
                    {
                        "excerpt": item["evidence_excerpt"],
                        "page": item["evidence_page"],
                        "report_title": "FY2025 Annual Report",
                        "score": item["verification_confidence"],
                        "match_type": "precomputed_demo",
                    }
                ],
                explanation=item["explanation"],
                verification_confidence=item["verification_confidence"],
                comparison_notes=item["comparison_notes"],
            )
        )
    db.commit()
