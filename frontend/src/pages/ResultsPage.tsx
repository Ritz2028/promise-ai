import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  Download,
  FileSpreadsheet,
  FileText,
  Filter,
  Info,
  Search,
  Sparkles,
} from 'lucide-react';
import { api } from '../lib/api';
import type { AnalysisDetail, PromiseStatus } from '../lib/types';
import { StatusBadge } from '../components/StatusBadge';
import { ConfidenceBar } from '../components/ConfidenceBar';

export function ResultsPage() {
  const { analysisId } = useParams();
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | PromiseStatus>('ALL');
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [search, setSearch] = useState('');

  useEffect(() => {
    setLoading(true);
    setError('');
    const fetcher = analysisId ? api.getAnalysis(Number(analysisId)) : api.getDemoAnalysis();
    fetcher
      .then(setAnalysis)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load analysis'))
      .finally(() => setLoading(false));
  }, [analysisId]);

  const categories = useMemo(() => {
    if (!analysis) return [];
    return Array.from(new Set(analysis.promises.map((p) => p.category))).sort();
  }, [analysis]);

  const filtered = useMemo(() => {
    if (!analysis) return [];
    return analysis.promises.filter((p) => {
      if (statusFilter !== 'ALL' && p.effective_status !== statusFilter) return false;
      if (categoryFilter !== 'ALL' && p.category !== categoryFilter) return false;
      if (search.trim()) {
        const q = search.toLowerCase();
        const hay = `${p.original_statement} ${p.evidence_excerpt} ${p.category} ${p.target_metric}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [analysis, statusFilter, categoryFilter, search]);

  if (loading) {
    return <div className="py-20 text-center text-sm text-slate-500">Loading verification scorecard...</div>;
  }
  if (error || !analysis) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        {error || 'Analysis not found.'}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-navy-900 tracking-tight">
              {analysis.company_name}
            </h1>
            {analysis.is_demo && (
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-violet-100 text-violet-700 text-[11px] font-bold">
                <Sparkles className="w-3 h-3" />
                Illustrative Precomputed Demo
              </span>
            )}
          </div>
          <p className="text-sm text-slate-600 mt-1">{analysis.title}</p>
          <p className="text-xs text-slate-500 mt-1">{analysis.summary}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <a
            href={api.pdfExportUrl(analysis.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-xs font-semibold transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Export PDF Scorecard
          </a>
          <a
            href={api.csvExportUrl(analysis.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 text-xs font-semibold transition-colors"
          >
            <FileSpreadsheet className="w-3.5 h-3.5" />
            Export CSV
          </a>
          <a
            href={api.reportDownloadUrl(analysis.baseline_report_id)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-slate-600 text-xs font-medium transition-colors"
          >
            <FileText className="w-3.5 h-3.5" />
            FY{analysis.baseline_year} PDF
          </a>
          <a
            href={api.reportDownloadUrl(analysis.outcome_report_id)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white hover:bg-slate-50 border border-slate-200 text-slate-600 text-xs font-medium transition-colors"
          >
            <FileText className="w-3.5 h-3.5" />
            FY{analysis.outcome_year} PDF
          </a>
        </div>
      </div>

      {/* Scorecard strip */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="rounded-xl bg-navy-900 text-white p-4">
          <div className="text-[11px] text-blue-200">Fulfilment Rate*</div>
          <div className="text-2xl font-extrabold mt-1">
            {analysis.fulfilment_pct !== null ? `${analysis.fulfilment_pct.toFixed(1)}%` : 'N/A'}
          </div>
        </div>
        <div className="rounded-xl bg-white border border-slate-200 p-4">
          <div className="text-[11px] text-slate-500">Total Promises</div>
          <div className="text-2xl font-bold text-navy-900 mt-1 tabular-nums">{analysis.total_promises}</div>
        </div>
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4">
          <div className="text-[11px] text-emerald-700 font-medium">KEPT</div>
          <div className="text-2xl font-bold text-emerald-800 mt-1 tabular-nums">{analysis.kept_count}</div>
        </div>
        <div className="rounded-xl bg-rose-50 border border-rose-200 p-4">
          <div className="text-[11px] text-rose-700 font-medium">MISSED</div>
          <div className="text-2xl font-bold text-rose-800 mt-1 tabular-nums">{analysis.missed_count}</div>
        </div>
        <div className="rounded-xl bg-amber-50 border border-amber-200 p-4">
          <div className="text-[11px] text-amber-700 font-medium">UNCLEAR</div>
          <div className="text-2xl font-bold text-amber-800 mt-1 tabular-nums">{analysis.unclear_count}</div>
        </div>
      </div>

      <div className="rounded-lg bg-slate-100 border border-slate-200 px-3.5 py-2 flex items-center gap-2 text-[11px] text-slate-600">
        <Info className="w-3.5 h-3.5 text-slate-500 shrink-0" />
        *Fulfilment = Kept / (Kept + Missed) × 100. UNCLEAR commitments are excluded from the denominator and disclosed transparently.
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center bg-white border border-slate-200 rounded-xl p-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search commitments, evidence, or metrics..."
            className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-slate-200 focus:ring-2 focus:ring-blue-500 focus:outline-none"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as 'ALL' | PromiseStatus)}
            className="px-3 py-1.5 text-xs font-medium rounded-lg border border-slate-200 bg-white"
          >
            <option value="ALL">All Statuses</option>
            <option value="KEPT">KEPT</option>
            <option value="MISSED">MISSED</option>
            <option value="UNCLEAR">UNCLEAR</option>
          </select>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-1.5 text-xs font-medium rounded-lg border border-slate-200 bg-white"
          >
            <option value="ALL">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Promise cards */}
      <div className="space-y-3">
        {filtered.map((p) => (
          <Link
            key={p.id}
            to={`/commitments/${p.id}`}
            className="block rounded-2xl bg-white border border-slate-200 hover:border-blue-400 hover:shadow-md p-5 transition-all"
          >
            <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
              <div className="flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <StatusBadge status={p.effective_status} />
                  <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px] font-medium">
                    {p.category}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    Baseline p.{p.source_page}
                    {p.evidence_page ? ` → Outcome p.${p.evidence_page}` : ''}
                  </span>
                  {p.human_flagged && (
                    <span className="px-2 py-0.5 rounded bg-violet-100 text-violet-700 text-[10px] font-bold">
                      HUMAN REVIEWED
                    </span>
                  )}
                </div>
                <p className="text-sm font-semibold text-navy-900 leading-snug">
                  “{p.original_statement}”
                </p>
                <p className="text-xs text-slate-600 mt-2 leading-relaxed">{p.explanation}</p>
              </div>

              <div className="md:w-56 shrink-0 flex flex-col gap-2 bg-slate-50 rounded-xl p-3 border border-slate-100">
                <div className="flex justify-between text-[11px]">
                  <span className="text-slate-500">Target</span>
                  <span className="font-semibold text-navy-900">{p.target_value || '—'}</span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-slate-500">Actual</span>
                  <span className="font-semibold text-navy-900">{p.actual_value || 'Not disclosed'}</span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-slate-500">Deadline</span>
                  <span className="font-medium text-slate-700">{p.deadline || '—'}</span>
                </div>
                <div className="pt-1 border-t border-slate-200">
                  <ConfidenceBar value={p.verification_confidence} label="Confidence" />
                </div>
              </div>
            </div>
          </Link>
        ))}

        {filtered.length === 0 && (
          <div className="rounded-xl bg-white border border-slate-200 p-10 text-center text-sm text-slate-500">
            No commitments match your current filters.
          </div>
        )}
      </div>
    </div>
  );
}
