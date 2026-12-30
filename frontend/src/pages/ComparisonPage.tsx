import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Scale } from 'lucide-react';
import { api } from '../lib/api';
import type { DashboardData } from '../lib/types';

export function ComparisonPage() {
  const [data, setData] = useState<DashboardData | null>(null);

  useEffect(() => {
    api.getDashboard().then(setData);
  }, []);

  if (!data) {
    return <div className="py-20 text-center text-sm text-slate-500">Loading company comparison...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight flex items-center gap-2">
            <Scale className="w-6 h-6 text-blue-600" />
            Company Comparison
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Compare verified commitment fulfilment across analyzed organizations.
          </p>
        </div>
        <Link
          to="/upload"
          className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
        >
          + Add Company Reports
        </Link>
      </div>

      <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
        <h2 className="text-sm font-bold text-navy-900 mb-4">Fulfilment Outcomes by Company</h2>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.company_scorecards}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Legend />
              <Bar dataKey="kept" name="KEPT" fill="#059669" radius={[4, 4, 0, 0]} />
              <Bar dataKey="missed" name="MISSED" fill="#dc2626" radius={[4, 4, 0, 0]} />
              <Bar dataKey="unclear" name="UNCLEAR" fill="#d97706" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        {data.company_scorecards.map((c) => (
          <div key={c.company_id} className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-bold text-navy-900">{c.name}</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  {c.sector} {c.ticker ? `• ${c.ticker}` : ''}
                </p>
              </div>
              {c.is_demo && (
                <span className="px-2 py-0.5 rounded bg-violet-100 text-violet-700 text-[10px] font-bold">
                  DEMO
                </span>
              )}
            </div>
            <div className="mt-5 text-3xl font-extrabold text-navy-900">
              {c.fulfilment_pct !== null ? `${c.fulfilment_pct.toFixed(1)}%` : 'N/A'}
            </div>
            <div className="text-[11px] text-slate-500">Fulfilment Rate (excluding UNCLEAR)</div>
            <div className="mt-4 pt-3 border-t border-slate-100 grid grid-cols-3 text-center text-xs">
              <div>
                <div className="font-bold text-emerald-700">{c.kept}</div>
                <div className="text-slate-500 text-[10px]">KEPT</div>
              </div>
              <div>
                <div className="font-bold text-rose-700">{c.missed}</div>
                <div className="text-slate-500 text-[10px]">MISSED</div>
              </div>
              <div>
                <div className="font-bold text-amber-700">{c.unclear}</div>
                <div className="text-slate-500 text-[10px]">UNCLEAR</div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
