import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { History, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import type { Analysis } from '../lib/types';

export function HistoryPage() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .listAnalyses()
      .then(setAnalyses)
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this analysis?')) return;
    await api.deleteAnalysis(id);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight flex items-center gap-2">
            <History className="w-6 h-6 text-blue-600" />
            Analysis History
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            All completed, processing, and historical annual report audits.
          </p>
        </div>
        <Link
          to="/upload"
          className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
        >
          + New Analysis
        </Link>
      </div>

      <div className="rounded-2xl bg-white border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">Loading history...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase tracking-wider">
                <tr>
                  <th className="px-6 py-3 text-left font-semibold">Company</th>
                  <th className="px-6 py-3 text-left font-semibold">Title</th>
                  <th className="px-4 py-3 text-center font-semibold">Status</th>
                  <th className="px-4 py-3 text-center font-semibold">Promises</th>
                  <th className="px-4 py-3 text-right font-semibold">Fulfilment*</th>
                  <th className="px-4 py-3 text-left font-semibold">Engine</th>
                  <th className="px-6 py-3 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {analyses.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-3.5 font-semibold text-navy-900">
                      {a.company_name}
                      {a.is_demo && (
                        <span className="ml-2 px-1.5 py-0.5 rounded bg-violet-100 text-violet-700 text-[10px] font-bold">
                          DEMO
                        </span>
                      )}
                    </td>
                    <td className="px-6 py-3.5 text-slate-600">{a.title}</td>
                    <td className="px-4 py-3.5 text-center">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold ${
                          a.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : a.status === 'failed'
                            ? 'bg-rose-50 text-rose-700'
                            : 'bg-blue-50 text-blue-700'
                        }`}
                      >
                        {a.status}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-center tabular-nums">{a.total_promises}</td>
                    <td className="px-4 py-3.5 text-right font-bold tabular-nums">
                      {a.fulfilment_pct !== null ? `${a.fulfilment_pct.toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-500">{a.engine_mode}</td>
                    <td className="px-6 py-3.5 text-right">
                      <div className="inline-flex items-center gap-3">
                        <Link
                          to={a.status === 'completed' ? `/results/${a.id}` : `/processing/${a.id}`}
                          className="text-xs font-semibold text-blue-600 hover:underline"
                        >
                          Open
                        </Link>
                        {!a.is_demo && (
                          <button
                            onClick={() => handleDelete(a.id)}
                            className="text-slate-400 hover:text-rose-600"
                            title="Delete analysis"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
