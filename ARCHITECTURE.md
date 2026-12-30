# PROMISE.AI Architecture

## Overview

PROMISE.AI follows a modular full-stack architecture separating document processing, commitment extraction, hybrid RAG evidence retrieval, deterministic + LLM verification, and an enterprise React dashboard.

```mermaid
flowchart LR
    U[User / Analyst] --> FE["React + TypeScript + Vite Frontend"]
    FE -->|REST JSON / JWT| API["FastAPI Backend"]
    API --> DB[(SQLite / PostgreSQL)]
    API --> DP["Document Processing Engine (PyMuPDF + OCR fallback)"]
    DP --> PE["Promise Extraction Engine (Gemini JSON / Rule Fallback)"]
    DP --> RAG["Hybrid RAG Retriever (ChromaDB + TF-IDF + Numeric/Keyword)"]
    PE --> VE["Verification Engine (Deterministic Math + Gemini Reasoning)"]
    RAG --> VE
    VE --> DB
    API --> PDF["ReportLab PDF Scorecard & CSV Export"]
```

## Core Backend Engines (`backend/app/engines/`)

1. **`document_processor.py`**
   - Validates file extension, PDF magic header (`%PDF-`), and size limits.
   - Extracts text page-by-page with PyMuPDF and multi-column reading-order reconstruction.
   - Falls back to optional OCR (`pytesseract` + Pillow) when pages have near-zero text.

2. **`promise_extractor.py`**
   - Uses Gemini structured JSON output (`GEMINI_API_KEY`) when configured.
   - Falls back cleanly to deterministic commitment extraction across 11 corporate categories, filtering out vague aspirations.

3. **`evidence_retriever.py`**
   - Splits outcome reports into overlapping sentence-aligned chunks preserving page numbers and report identity.
   - Combines semantic vector search (ChromaDB when installed, otherwise scikit-learn TF-IDF cosine similarity) with keyword and numerical token boosting.

4. **`verification_engine.py`**
   - Performs deterministic Python numerical comparisons with unit normalization (`$M` ↔ `$B`, `%`, `stores`, `employees`, `bps`, etc.).
   - Detects incompatible units, revised baselines, deferred deadlines, and contradictory disclosures.
   - Never fabricates evidence: returns `UNCLEAR` whenever evidence is absent or non-comparable.
   - Computes `Fulfilment % = Kept / (Kept + Missed) × 100` (excluding `UNCLEAR`).

5. **`pdf_generator.py`**
   - Generates the fictional `NOVA RETAIL GROUP` FY2023 & FY2025 annual report PDFs.
   - Generates downloadable Accountability Scorecard PDFs.

## Security Controls

- Salted `scrypt` password hashing (`hashlib.scrypt` + `hmac.compare_digest`).
- Signed HS256 JWT tokens with expiration.
- In-memory sliding-window per-IP rate limiting middleware.
- Strict PDF upload validation and sanitized filenames.
- Environment-based secret management (`.env` gitignored; `.env.example` committed).
