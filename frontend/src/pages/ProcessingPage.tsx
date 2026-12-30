import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { CheckCircle2, Loader2, XCircle } from 'lucide-react';
import { api } from '../lib/api';
import type { AnalysisDetail } from '../lib/types';

const STAGES = [
  { label: 'Extracting text from annual reports', threshold: 15 },
  { label: 'Extracting corporate promises & targets', threshold: 38 },
  { label: 'Building hybrid RAG evidence index', threshold: 60 },
  { label: 'Verifying commitments against reported evidence', threshold: 78 },
  { label: 'Generating accountability scorecard', threshold: 100 },
];

export function ProcessingPage() {
  const { analysisId } = useParams();
  const navigate = useNavigate();
  const [analysis, setAnalysis] = useState<AnalysisDetail | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!analysisId) return;
    let active = true;
    const poll = async () => {
      try {
        const res = await api.getAnalysis(Number(analysisId));
        if (!active) return;
        setAnalysis(res);
        if (res.status === 'completed') {
          setTimeout(() => {
            if (active) navigate(`/results/${res.id}`);
          }, 900);
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : 'Unable to fetch status');
      }
    };
    poll();
    const timer = setInterval(poll, 1500);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [analysisId, navigate]);

  return (
    <div className="max-w-2xl mx-auto py-8">
      <div className="rounded-2xl bg-white border border-slate-200 p-8 shadow-sm">
        <div className="flex items-center gap-3 mb-6">
          {analysis?.status === 'completed' ? (
            <CheckCircle2 className="w-8 h-8 text-emerald-600" />
          ) : analysis?.status === 'failed' ? (
            <XCircle className="w-8 h-8 text-rose-600" />
          ) : (
            <Loader2 className="w-8 h-8 text-blue-600 animate-spin" />
          )}
          <div>
            <h1 className="text-xl font-bold text-navy-900">
              {analysis?.status === 'completed'
                ? 'Verification Complete'
                : analysis?.status === 'failed'
                ? 'Verification Failed'
                : 'Running Verification Pipeline'}
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              {analysis?.current_stage || 'Initializing pipeline...'}
            </p>
          </div>
        </div>

        <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden mb-6">
          <div
            className="h-full bg-gradient-to-r from-blue-600 to-violet-600 transition-all duration-500 rounded-full"
            style={{ width: `${analysis?.progress || 10}%` }}
          />
        </div>

        <div className="space-y-3">
          {STAGES.map((stage) => {
            const done = (analysis?.progress || 0) >= stage.threshold;
            return (
              <div
                key={stage.label}
                className={`flex items-center justify-between px-4 py-2.5 rounded-xl border text-xs ${
                  done
                    ? 'bg-emerald-50/70 border-emerald-200 text-emerald-800 font-medium'
                    : 'bg-slate-50 border-slate-200 text-slate-500'
                }`}
              >
                <span>{stage.label}</span>
                <span>{done ? 'Done' : 'Pending'}</span>
              </div>
            );
          })}
        </div>

        {(error || analysis?.error_message) && (
          <div className="mt-5 rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-700">
            {error || analysis?.error_message}
          </div>
        )}

        <div className="mt-6 flex justify-end">
          <Link to="/results" className="text-xs font-semibold text-blue-600 hover:underline">
            Return to results →
          </Link>
        </div>
      </div>
    </div>
  );
}
