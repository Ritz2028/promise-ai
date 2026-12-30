import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, BookOpen, Flag, Save, ShieldCheck } from 'lucide-react';
import { api } from '../lib/api';
import type { PromiseItem, PromiseStatus } from '../lib/types';
import { StatusBadge } from '../components/StatusBadge';
import { ConfidenceBar } from '../components/ConfidenceBar';

export function CommitmentDetailPage() {
  const { promiseId } = useParams();
  const [item, setItem] = useState<PromiseItem | null>(null);
  const [overrideStatus, setOverrideStatus] = useState<string>('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (!promiseId) return;
    api
      .getPromise(Number(promiseId))
      .then((p) => {
        setItem(p);
        setOverrideStatus(p.human_override_status || '');
        setNotes(p.human_notes || '');
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load commitment'));
  }, [promiseId]);

  const handleReviewSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!item) return;
    setSaving(true);
    setSavedMsg('');
    try {
      const updated = await api.reviewPromise(item.id, {
        human_flagged: Boolean(overrideStatus || notes.trim()),
        human_override_status: overrideStatus ? (overrideStatus as PromiseStatus) : null,
        human_notes: notes,
      });
      setItem(updated);
      setSavedMsg('Review saved and scorecard recalculated.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save review');
    } finally {
      setSaving(false);
    }
  };

  if (error) {
    return <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">{error}</div>;
  }
  if (!item) {
    return <div className="py-20 text-center text-sm text-slate-500">Loading commitment evidence...</div>;
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <Link
        to={`/results/${item.analysis_id}`}
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-navy-900"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        Back to Verification Results
      </Link>

      <div className="rounded-2xl bg-white border border-slate-200 p-6 sm:p-8 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <StatusBadge status={item.effective_status} size="lg" />
            <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-xs font-semibold">
              {item.category}
            </span>
          </div>
          <div className="w-56">
            <ConfidenceBar value={item.verification_confidence} label="Confidence" />
          </div>
        </div>

        {/* Side-by-side evidence comparison */}
        <div className="grid md:grid-cols-2 gap-6 mt-6">
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-5">
            <div className="flex items-center justify-between text-xs font-bold text-slate-600 mb-3">
              <span className="flex items-center gap-1.5">
                <BookOpen className="w-4 h-4 text-blue-600" />
                Original Promise (FY{item.reporting_year || '—'})
              </span>
              <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-[11px]">
                Page {item.source_page}
              </span>
            </div>
            <p className="text-sm font-medium text-navy-900 leading-relaxed">
              “{item.original_statement}”
            </p>
            <dl className="mt-4 pt-3 border-t border-slate-200 grid grid-cols-2 gap-3 text-xs">
              <div>
                <dt className="text-slate-500">Target Value</dt>
                <dd className="font-semibold text-navy-900 mt-0.5">{item.target_value || '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Deadline</dt>
                <dd className="font-semibold text-navy-900 mt-0.5">{item.deadline || '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Baseline</dt>
                <dd className="font-medium text-slate-700 mt-0.5">{item.baseline_value || '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Scope</dt>
                <dd className="font-medium text-slate-700 mt-0.5">{item.baseline_scope || '—'}</dd>
              </div>
            </dl>
          </div>

          <div className="rounded-xl bg-blue-50/40 border border-blue-200 p-5">
            <div className="flex items-center justify-between text-xs font-bold text-blue-900 mb-3">
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-blue-600" />
                Retrieved Outcome Evidence
              </span>
              <span className="px-2 py-0.5 rounded bg-white border border-blue-200 text-[11px]">
                {item.evidence_page ? `Page ${item.evidence_page}` : 'No page match'}
              </span>
            </div>
            <p className="text-sm text-slate-800 leading-relaxed">
              {item.evidence_excerpt
                ? `“${item.evidence_excerpt}”`
                : 'No supporting disclosure was found in the newer annual report.'}
            </p>
            <dl className="mt-4 pt-3 border-t border-blue-200/80 grid grid-cols-2 gap-3 text-xs">
              <div>
                <dt className="text-slate-500">Reported Actual</dt>
                <dd className="font-semibold text-navy-900 mt-0.5">{item.actual_value || 'Not disclosed'}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Source Report</dt>
                <dd className="font-medium text-slate-700 mt-0.5">{item.evidence_report_title || '—'}</dd>
              </div>
              <div className="col-span-2">
                <dt className="text-slate-500">Scope Assessment</dt>
                <dd className="font-medium text-slate-700 mt-0.5">{item.actual_scope || '—'}</dd>
              </div>
            </dl>
          </div>
        </div>

        {/* AI Explanation */}
        <div className="mt-6 rounded-xl bg-navy-900 text-white p-5">
          <div className="text-xs font-semibold text-blue-300 uppercase tracking-wider mb-1.5">
            Verification Reasoning
          </div>
          <p className="text-sm text-slate-100 leading-relaxed">{item.explanation}</p>
        </div>

        {/* Human Review / Override */}
        <form onSubmit={handleReviewSave} className="mt-6 rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
            <Flag className="w-4 h-4 text-violet-600" />
            Human Analyst Review & Override
          </div>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Override Classification
              </label>
              <select
                value={overrideStatus}
                onChange={(e) => setOverrideStatus(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="">Use AI verdict ({item.status})</option>
                <option value="KEPT">KEPT</option>
                <option value="MISSED">MISSED</option>
                <option value="UNCLEAR">UNCLEAR</option>
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reviewer Notes
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Explain why you flagged or adjusted this classification..."
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300"
              />
            </div>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-xs text-emerald-700 font-medium">{savedMsg}</span>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-violet-600 hover:bg-violet-700 text-white text-xs font-semibold transition-colors disabled:opacity-60"
            >
              <Save className="w-3.5 h-3.5" />
              {saving ? 'Saving...' : 'Save Review'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
