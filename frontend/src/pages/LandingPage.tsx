import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileSearch,
  FileText,
  Scale,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';

export function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Hero */}
      <div className="gradient-hero text-white">
        <header className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-900/40">
              <BarChart3 className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-lg tracking-tight">
              PROMISE<span className="text-blue-400">.AI</span>
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-8 text-sm text-slate-300">
            <Link to="/dashboard" className="hover:text-white transition-colors">Dashboard</Link>
            <Link to="/results" className="hover:text-white transition-colors">Live Demo</Link>
            <Link to="/upload" className="hover:text-white transition-colors">Upload Reports</Link>
            <Link to="/compare" className="hover:text-white transition-colors">Compare</Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link
              to="/auth"
              className="px-4 py-2 rounded-lg text-sm font-medium text-slate-200 hover:text-white transition-colors"
            >
              Sign In
            </Link>
            <Link
              to="/dashboard"
              className="px-4 py-2 rounded-lg text-sm font-semibold bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-900/30 transition-colors"
            >
              Open Dashboard
            </Link>
          </div>
        </header>

        <section className="max-w-7xl mx-auto px-6 pt-16 pb-24 grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/15 border border-blue-400/30 text-blue-200 text-xs font-medium mb-6">
              <Sparkles className="w-3.5 h-3.5" />
              AI Corporate Accountability Intelligence
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.08]">
              From Corporate Promises to{' '}
              <span className="bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-transparent">
                Verified Accountability.
              </span>
            </h1>
            <p className="mt-6 text-lg text-slate-300 max-w-2xl leading-relaxed">
              Upload two annual reports from the same company. PROMISE.AI extracts measurable
              commitments, retrieves exact evidence via hybrid RAG, and verifies outcomes as{' '}
              <span className="text-emerald-300 font-semibold">KEPT</span>,{' '}
              <span className="text-rose-300 font-semibold">MISSED</span>, or{' '}
              <span className="text-amber-300 font-semibold">UNCLEAR</span> with page-level
              citations.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-sm shadow-xl shadow-blue-900/40 transition-all"
              >
                Explore Live Demo
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/upload"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/20 text-white font-semibold text-sm backdrop-blur transition-all"
              >
                Upload Annual Reports
              </Link>
            </div>
            <p className="mt-4 text-xs text-slate-400">
              No API key required for demo mode • Illustrative dataset: NOVA RETAIL GROUP (FY2023 vs FY2025)
            </p>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-2xl bg-navy-800/90 border border-slate-700/70 p-6 shadow-2xl backdrop-blur">
              <div className="flex items-center justify-between text-xs text-slate-400 pb-4 border-b border-slate-700/70">
                <span className="font-semibold text-slate-200">NOVA RETAIL GROUP (Illustrative)</span>
                <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-semibold">
                  70.0% Fulfilment
                </span>
              </div>
              <div className="mt-4 space-y-3">
                {[
                  {
                    promise: 'Open 100 new retail stores by FY2025',
                    evidence: 'Opened 108 stores (p.3)',
                    status: 'KEPT',
                    cls: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/30',
                  },
                  {
                    promise: 'Reduce carbon emissions by 30% vs FY2023',
                    evidence: 'Declined 12% (p.5)',
                    status: 'MISSED',
                    cls: 'text-rose-300 bg-rose-500/15 border-rose-500/30',
                  },
                  {
                    promise: '100% recyclable private-label packaging',
                    evidence: 'Baseline revised (p.5)',
                    status: 'UNCLEAR',
                    cls: 'text-amber-300 bg-amber-500/15 border-amber-500/30',
                  },
                ].map((row, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl bg-navy-900/80 border border-slate-700/60 p-3.5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="text-xs font-medium text-white">{row.promise}</div>
                        <div className="text-[11px] text-slate-400 mt-1">{row.evidence}</div>
                      </div>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border shrink-0 ${row.cls}`}>
                        {row.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              <div className="mt-4 pt-3 border-t border-slate-700/60 text-[11px] text-slate-400 flex items-center justify-between">
                <span>Fulfilment = Kept / (Kept + Missed) × 100</span>
                <Link to="/results" className="text-blue-300 hover:text-blue-200 font-medium">
                  View all 13 →
                </Link>
              </div>
            </div>
          </div>
        </section>
      </div>

      {/* How it works */}
      <section className="max-w-7xl mx-auto px-6 py-20">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-3xl font-bold text-navy-900 tracking-tight">
            Built for Evidence-Based Audit Rigor
          </h2>
          <p className="mt-3 text-slate-600">
            Every classification pairs deterministic numerical checks with semantic reasoning and
            exact page-level source citations.
          </p>
        </div>

        <div className="mt-14 grid md:grid-cols-3 gap-6">
          {[
            {
              icon: FileText,
              title: '1. Structured Extraction',
              desc: 'Parses PDF annual reports page-by-page using PyMuPDF with OCR fallback, isolating concrete commitments, baselines, and deadlines from vague commentary.',
            },
            {
              icon: FileSearch,
              title: '2. Hybrid RAG Retrieval',
              desc: 'Chunks outcome reports with page metadata and retrieves matching disclosures via semantic vector similarity plus numerical and keyword boosting.',
            },
            {
              icon: ShieldCheck,
              title: '3. Deterministic + LLM Audit',
              desc: 'Validates numerical targets, units, scope, and deadlines in Python, then synthesizes KEPT, MISSED, or UNCLEAR verdicts with human override support.',
            },
          ].map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-slate-200 bg-slate-50/70 p-6 hover:shadow-md transition-shadow"
              >
                <div className="w-10 h-10 rounded-xl bg-blue-600 text-white flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-bold text-navy-900">{feat.title}</h3>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{feat.desc}</p>
              </div>
            );
          })}
        </div>

        <div className="mt-14 rounded-2xl bg-navy-900 text-white p-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div>
            <div className="flex items-center gap-2 text-blue-300 text-xs font-semibold uppercase tracking-wider">
              <Scale className="w-4 h-4" />
              Transparent Methodology
            </div>
            <h3 className="text-xl font-bold mt-2">
              Never Fabricates Evidence. Always Discloses Uncertainty.
            </h3>
            <p className="text-sm text-slate-300 mt-1.5 max-w-2xl">
              If a baseline changes, units are incompatible, or disclosures are missing, PROMISE.AI
              classifies the promise as UNCLEAR and excludes it from the fulfilment denominator.
            </p>
          </div>
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-white text-navy-900 font-semibold text-sm hover:bg-slate-100 shrink-0 transition-colors"
          >
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            Launch Live Demo
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-xs text-slate-500">
        PROMISE.AI — From Corporate Promises to Verified Accountability. MIT Licensed. Fictional demo
        company data is clearly labeled as illustrative.
      </footer>
    </div>
  );
}
