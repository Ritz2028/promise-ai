# PROMISE.AI

**From Corporate Promises to Verified Accountability.**

PROMISE.AI is an end-to-end AI corporate accountability platform. Upload two annual reports from the same company—an older report containing corporate commitments and a newer report containing reported outcomes—and PROMISE.AI extracts measurable targets, retrieves exact evidence with hybrid RAG, and verifies each commitment as **KEPT**, **MISSED**, or **UNCLEAR** with page-level citations.

## Key Features

- **Document Processing Engine:** Page-by-page PDF extraction with PyMuPDF, multi-column ordering, OCR fallback support, and strict file validation.
- **Promise Extraction Engine:** Gemini API structured JSON extraction across 11 corporate categories (with deterministic rule-based fallback when no API key is configured).
- **Hybrid RAG Evidence Retrieval:** Overlapping sentence-aligned chunking with semantic vector similarity (ChromaDB optional / TF-IDF dense cosine) + keyword & numerical token matching.
- **Verification Engine:** Deterministic numerical checks (units, baselines, deadlines, contradictions) paired with LLM semantic reasoning.
- **Live Illustrative Demo:** Preloaded fictional company **NOVA RETAIL GROUP** (`FY2023 Annual Report` vs `FY2025 Annual Report`) with 13 commitments and real generated PDFs. No API key required.
- **Human-in-the-Loop Review:** Flag and override classifications with reviewer notes; scorecards recalculate automatically.
- **Exports & Analytics:** Interactive Recharts dashboards, company comparison, searchable promise database, downloadable PDF scorecards, and CSV exports.
- **Security:** Salted `scrypt` password hashing, HS256 JWT auth, upload validation, and per-IP rate limiting.

## Methodology Disclosure

```
Fulfilment Percentage = Kept / (Kept + Missed) × 100
```

`UNCLEAR` commitments are excluded from the denominator and disclosed transparently in the UI and exported reports. This metric evaluates disclosed commitment execution only and is not a comprehensive rating of overall company quality.

## Demo Video

- **Watch / Download (GitHub Release Asset):** [PROMISE_AI_Product_Demo.mp4](https://github.com/Ritz2028/promise-ai/releases/download/v1.0.0/PROMISE_AI_Product_Demo.mp4) (1920×1080, H.264 MP4, 2.93 MB)
- Local path: `demo/PROMISE_AI_Product_Demo.mp4`
- Scene-by-scene script: [`demo/VIDEO_SCRIPT.md`](demo/VIDEO_SCRIPT.md)

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router
- **Backend:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2, PyMuPDF, ReportLab, scikit-learn, NumPy, Gemini API (`google-genai`)
- **Database:** SQLite (local dev) / PostgreSQL (production)
- **DevOps:** Docker, Docker Compose, GitHub Actions CI, Render / Cloud Run ready

## Quick Start (Local)

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API Docs: `http://127.0.0.1:8000/docs`  
Health Check: `http://127.0.0.1:8000/api/health`

Set `GEMINI_API_KEY` in a root `.env` file (see `.env.example`) to enable live Gemini extraction and reasoning.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

App URL: `http://localhost:5173`

### 3. Demo Credentials (Optional)

You can explore the live demo without signing in. To test authenticated flows:
- Email: `demo@promise.ai`
- Password: `PromiseDemo2026!`

## Running Tests

```bash
cd backend
PYTHONPATH=. pytest tests/test_promise_ai.py -v
```

All 10 required verification scenarios (fulfilled, missed, insufficient evidence, different wording, changed deadline, incompatible units, changed baseline, scanned PDF, multiple commitments in one paragraph, contradictory statements) plus API integration tests are included.

## Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

## License

[MIT License](LICENSE)
