# PROMISE.AI — Product Demonstration Video Script

**File:** `demo/PROMISE_AI_Product_Demo.mp4`  
**Resolution:** 1920 × 1080 (Full HD, H.264 MP4)  
**Mode Shown:** Live running web application using the precomputed illustrative `NOVA RETAIL GROUP` dataset (FY2023 vs FY2025) plus real PDF upload workflow.

---

## Scene 1 — Introduction (Landing Page)
- **Visual:** PROMISE.AI hero section on dark navy & blue/violet canvas, tagline *"From Corporate Promises to Verified Accountability."* and sample accountability card.
- **Narration / Caption:** *"PROMISE.AI is an AI-powered corporate accountability platform that verifies whether companies fulfilled their publicly stated commitments."*

## Scene 2 — Analytics Dashboard
- **Visual:** Navigate to `/dashboard`. Highlight total companies analyzed, total promises (13), KEPT (7), MISSED (3), UNCLEAR (3), Fulfilment Rate (`70.0%`, excluding UNCLEAR), category breakdown bar chart, outcome distribution pie chart, and recent analyses table.
- **Narration / Caption:** *"The dashboard summarizes every audited promise with transparent methodology disclosure: Fulfilment = Kept / (Kept + Missed) × 100."*

## Scene 3 — Document Upload
- **Visual:** Navigate to `/upload`. Enter a sample company profile and attach the actual generated `NOVA_RETAIL_FY2023_Annual_Report.pdf` and `NOVA_RETAIL_FY2025_Annual_Report.pdf`.
- **Narration / Caption:** *"Analysts upload two PDF annual reports for the same company—an older commitments report and a newer outcomes report."*

## Scene 4 — AI Analysis Pipeline
- **Visual:** Show the verification pipeline screen (`/processing/:id`) tracking text extraction, structured promise extraction, hybrid RAG evidence retrieval, and deterministic + LLM verification. Clearly label when running without a live `GEMINI_API_KEY` (hybrid/rule fallback vs precomputed demo).
- **Narration / Caption:** *"PROMISE.AI extracts measurable targets page-by-page, builds a hybrid RAG index, and compares targets against reported evidence."*

## Scene 5 — Verification Results & Evidence Drill-Down
- **Visual:** Open `/results` (NOVA RETAIL GROUP precomputed illustrative demo), filter by `KEPT`, `MISSED`, and `UNCLEAR`, then open individual commitment detail pages showing side-by-side baseline quotes, outcome excerpts, exact page citations, deterministic reasoning, and human analyst review override controls.
- **Narration / Caption:** *"Every verdict is backed by exact quotes, page numbers from both reports, numerical comparisons, and explicit UNCLEAR handling when baselines change or evidence is missing."*

## Scene 6 — Accountability Scorecard & Comparison
- **Visual:** Show the Company Comparison page (`/compare`) and scorecard export options (PDF & CSV).
- **Narration / Caption:** *"Teams can compare fulfilment across companies and export audit-ready PDF scorecards and CSV datasets."*

## Scene 7 — Conclusion
- **Visual:** Return to `/dashboard` with the final closing caption.
- **Narration / Caption:** *"PROMISE.AI — Turning Corporate Promises into Verified Accountability."*
