"""
PDF Generation utilities using ReportLab.
1) Generates realistic annual report PDFs for the fictional NOVA RETAIL GROUP demo.
2) Exports polished Accountability Scorecard PDFs for any completed analysis.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

NAVY = colors.HexColor("#0B1220")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
BLUE = colors.HexColor("#2563EB")
LIGHT_BG = colors.HexColor("#F1F5F9")
GREEN = colors.HexColor("#059669")
RED = colors.HexColor("#DC2626")
AMBER = colors.HexColor("#D97706")


def _build_annual_report_pdf(output_path: Path, title: str, subtitle: str, pages_content: list[dict]) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=NAVY, fontSize=24, leading=30, spaceAfter=12)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=BLUE, fontSize=14, leading=18, spaceBefore=8, spaceAfter=8)
    body = ParagraphStyle("Body", parent=styles["BodyText"], textColor=SLATE, fontSize=10.2, leading=15, spaceAfter=10)
    disclaimer = ParagraphStyle("Disc", parent=styles["Italic"], textColor=MUTED, fontSize=8.5, leading=12)

    story = [
        Spacer(1, 1.4 * inch),
        Paragraph("NOVA RETAIL GROUP", ParagraphStyle("Brand", fontSize=12, textColor=BLUE, spaceAfter=8)),
        Paragraph(title, h1),
        Paragraph(subtitle, ParagraphStyle("Sub", fontSize=13, textColor=MUTED, leading=18, spaceAfter=24)),
        Spacer(1, 3.2 * inch),
        Paragraph(
            "ILLUSTRATIVE DEMO DOCUMENT — Nova Retail Group is a fictional company created solely for "
            "the PROMISE.AI interactive product demonstration. All figures are synthetic.",
            disclaimer,
        ),
        PageBreak(),
    ]

    for idx, section in enumerate(pages_content):
        story.append(Paragraph(section["heading"], h2))
        for para in section["paragraphs"]:
            story.append(Paragraph(para, body))
        if idx < len(pages_content) - 1:
            story.append(PageBreak())

    def draw_footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.75 * inch, 0.45 * inch, f"Nova Retail Group  |  {title} (Illustrative Demo)")
        canvas.drawRightString(letter[0] - 0.75 * inch, 0.45 * inch, f"Page {doc_obj.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    return output_path


def generate_nova_retail_reports(demo_dir: Path) -> tuple[Path, Path]:
    fy2023_path = demo_dir / "NOVA_RETAIL_FY2023_Annual_Report.pdf"
    fy2025_path = demo_dir / "NOVA_RETAIL_FY2025_Annual_Report.pdf"

    fy2023_pages = [
        {
            "heading": "Executive Summary & FY2025 Strategic Targets",
            "paragraphs": [
                "FY2023 marked a pivotal year of operational discipline and omnichannel investment for Nova Retail Group. Building on our $1.85 billion revenue base, management established clear, measurable commitments to guide execution through FY2025.",
                "We aim to grow total annual revenue to $2.4 billion by FY2025 through core comparable-store expansion, private-label growth, and digital channel scaling.",
                "We commit to expanding our operating margin by 200 bps relative to our FY2023 baseline of 6.4% by FY2025.",
                "We remain committed to excellence and creating long-term shareholder value in a dynamic consumer environment.",
            ],
        },
        {
            "heading": "Retail Footprint & Store Expansion Strategy",
            "paragraphs": [
                "Physical stores continue to serve as the cornerstone of customer acquisition and rapid local fulfillment across North America.",
                "We aim to open 100 new retail stores by FY2025, prioritizing high-growth suburban corridors and smaller-format neighborhood locations.",
                "We plan to remodel 45 existing flagship stores by FY2025 to integrate experiential zones and automated pickup lockers.",
            ],
        },
        {
            "heading": "Workforce, Talent & Operational Efficiency",
            "paragraphs": [
                "Our associates are central to delivering dependable service across every touchpoint. As store count and logistics capacity scale, we will invest in permanent jobs and training.",
                "We target hiring 2,500 net new permanent employees by FY2025 across retail operations, supply chain, and software engineering.",
                "We commit to reducing inventory shrinkage to 1.2% of revenue by FY2025, down from 1.7% in FY2023, through RFID tracking and store-level analytics.",
            ],
        },
        {
            "heading": "Climate, Carbon Emissions & Sustainability",
            "paragraphs": [
                "Nova Retail Group recognizes the urgency of decarbonizing retail operations and packaging supply chains.",
                "We aim to reduce Scope 1 and Scope 2 carbon emissions by 30% by FY2025 compared to our FY2023 baseline of 180,000 tCO2e.",
                "We commit to transitioning 80% of our corporate electricity consumption to renewable energy sources by FY2025.",
                "We plan to achieve 100% recyclable or compostable private-label packaging by FY2025.",
            ],
        },
        {
            "heading": "Digital Transformation & Supply Chain Infrastructure",
            "paragraphs": [
                "Scaling next-day delivery requires modern fulfillment infrastructure and unified commerce software.",
                "We aim to grow e-commerce share of total revenue to 32% by FY2025, up from 23% in FY2023.",
                "We commit to opening 3 new regional automated fulfillment centers by FY2025 to cut average delivery times.",
                "We plan to deploy AI-powered demand forecasting across 100% of our active retail stores by FY2025.",
                "We aim to electrify 25% of our last-mile delivery fleet by FY2025.",
            ],
        },
    ]

    fy2025_pages = [
        {
            "heading": "FY2025 Financial Performance Summary",
            "paragraphs": [
                "Nova Retail Group delivered resilient top-line momentum during FY2025 despite inflationary headwinds and heightened promotional activity in apparel.",
                "Total annual revenue reached $2.46 billion in FY2025, exceeding our $2.4 billion FY2025 target on strong grocery and home-essentials demand.",
                "Operating margin improved to 7.8% in FY2025, representing an expansion of 140 bps compared to the FY2023 baseline of 6.4%, falling short of the 200 bps improvement target due to elevated freight and wage costs.",
            ],
        },
        {
            "heading": "Store Network Expansion & Remodeling Update",
            "paragraphs": [
                "Real estate execution exceeded plan throughout the fiscal year with accelerated openings in Texas, Ohio, and the Pacific Northwest.",
                "We successfully opened 108 new retail stores during FY2025, surpassing our commitment to open 100 new retail stores by FY2025.",
                "Flagship store modernization progressed alongside core maintenance capital projects. Management notes that several remodel timelines shifted during Q3, and the company did not report an audited total count of completed flagship remodels for FY2025.",
            ],
        },
        {
            "heading": "Workforce & Operational Execution Review",
            "paragraphs": [
                "Investment in store-level productivity and automated scheduling balanced hiring needs with disciplined payroll management.",
                "During FY2025, Nova Retail Group added 2,640 net new permanent employees across retail, logistics, and technology teams, exceeding the 2,500 hiring target.",
                "Inventory shrinkage declined to 1.15% of revenue in FY2025, meeting and outperforming our target of 1.2% following full RFID deployment across high-shrink categories.",
            ],
        },
        {
            "heading": "Sustainability & Climate Disclosures (FY2025)",
            "paragraphs": [
                "While capital investments in LED retrofits and rooftop solar progressed, higher cooling loads at expanded logistics sites weighed on absolute emissions reductions.",
                "Scope 1 and Scope 2 carbon emissions declined by 12% in FY2025 compared to the FY2023 baseline of 180,000 tCO2e, missing our 30% reduction target.",
                "Renewable electricity accounted for 84% of corporate electricity consumption in FY2025, exceeding our 80% target.",
                "Regarding private-label packaging, our sustainability team adopted a revised baseline and new reporting definition separating rigid plastics from secondary transit cartons. Comparable FY2025 recyclable packaging share under the original FY2023 definition was not disclosed.",
            ],
        },
        {
            "heading": "Digital Commerce & Supply Chain Infrastructure",
            "paragraphs": [
                "Customer adoption of mobile ordering and curbside pickup remained strong throughout FY2025.",
                "E-commerce represented 34.2% of total FY2025 revenue, surpassing our 32% digital revenue share target.",
                "Two new regional automated fulfillment centers opened on schedule in FY2025. The third facility's commissioning deadline was postponed to FY2026 due to municipal permitting delays.",
                "AI-powered demand forecasting was successfully deployed across 100% of active retail stores as of Q4 FY2025, improving in-stock availability by 2.1 percentage points.",
                "Our last-mile electrification pilot remains under engineering evaluation. Final fleet electrification percentage figures were not reported in FY2025 disclosures.",
            ],
        },
    ]

    _build_annual_report_pdf(
        fy2023_path,
        "FY2023 Annual Report",
        "Forward Strategy, Commitments & Operational Targets (Through FY2025)",
        fy2023_pages,
    )
    _build_annual_report_pdf(
        fy2025_path,
        "FY2025 Annual Report",
        "Verified Performance Outcomes & Sustainability Disclosures",
        fy2025_pages,
    )
    return fy2023_path, fy2025_path


def generate_scorecard_pdf(analysis_dict: dict[str, Any], promises: list[dict[str, Any]]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("T", parent=styles["Heading1"], textColor=NAVY, fontSize=18, spaceAfter=4)
    sub_style = ParagraphStyle("S", parent=styles["Normal"], textColor=MUTED, fontSize=9.5, spaceAfter=12)
    cell_style = ParagraphStyle("C", parent=styles["Normal"], textColor=SLATE, fontSize=8.2, leading=11)
    note_style = ParagraphStyle("N", parent=styles["Italic"], textColor=MUTED, fontSize=7.8, leading=10)

    fulfilment = analysis_dict.get("fulfilment_pct")
    fulf_str = f"{fulfilment:.1f}%" if fulfilment is not None else "N/A"

    story = [
        Paragraph("PROMISE.AI — Accountability Scorecard", title_style),
        Paragraph(
            f"{analysis_dict.get('company_name', '')}  |  {analysis_dict.get('title', '')}  |  "
            f"Fulfilment: {fulf_str}",
            sub_style,
        ),
    ]

    summary_data = [
        ["Total Promises", "Kept", "Missed", "Unclear", "Fulfilment Rate*"],
        [
            str(analysis_dict.get("total_promises", 0)),
            str(analysis_dict.get("kept_count", 0)),
            str(analysis_dict.get("missed_count", 0)),
            str(analysis_dict.get("unclear_count", 0)),
            fulf_str,
        ],
    ]
    summary_table = Table(summary_data, colWidths=[1.4 * inch] * 5)
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("TEXTCOLOR", (1, 1), (1, 1), GREEN),
                ("TEXTCOLOR", (2, 1), (2, 1), RED),
                ("TEXTCOLOR", (3, 1), (3, 1), AMBER),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "*Methodology: Fulfilment Rate = Kept / (Kept + Missed) × 100. UNCLEAR commitments are excluded from the denominator. "
            "This metric evaluates disclosed commitment execution only and is not a comprehensive rating of overall company quality.",
            note_style,
        )
    )
    story.append(Spacer(1, 14))

    rows = [["Category", "Status", "Original Commitment (Page)", "Target vs Actual", "Evidence Page"]]
    for p in promises:
        st = p.get("effective_status") or p.get("status", "UNCLEAR")
        rows.append(
            [
                Paragraph(str(p.get("category", "")), cell_style),
                st,
                Paragraph(f"{str(p.get('original_statement', ''))[:160]} (p.{p.get('source_page', '?')})", cell_style),
                Paragraph(f"T: {p.get('target_value') or '—'}<br/>A: {p.get('actual_value') or '—'}", cell_style),
                f"p.{p.get('evidence_page')}" if p.get("evidence_page") else "—",
            ]
        )

    table = Table(rows, colWidths=[1.15 * inch, 0.72 * inch, 3.05 * inch, 1.45 * inch, 0.78 * inch], repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for i, p in enumerate(promises, start=1):
        st = p.get("effective_status") or p.get("status", "UNCLEAR")
        col = GREEN if st == "KEPT" else (RED if st == "MISSED" else AMBER)
        style_cmds.append(("TEXTCOLOR", (1, i), (1, i), col))
        style_cmds.append(("FONTNAME", (1, i), (1, i), "Helvetica-Bold"))
    table.setStyle(TableStyle(style_cmds))
    story.append(table)

    doc.build(story)
    return buf.getvalue()
