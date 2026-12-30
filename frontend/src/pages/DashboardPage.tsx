import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  ArrowUpRight,
  Building2,
  CheckCircle2,
  FileCheck2,
  HelpCircle,
  Info,
  XCircle,
} from 'lucide-react';
import { api } from '../lib/api';
import type { DashboardData } from '../lib/types';

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getDashboard()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load dashboard'));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        {error}
      </div>
    );
  }

  if (!data) {
    return <div className="py-20 text-center text-sm text-slate-500">Loading analytics dashboard...</div>;
  }

  const pieData = [
    { name: 'KEPT', value: data.kept_commitments, color: '#059669' },
    { name: 'MISSED', value: data.missed_commitments, color: '#dc2626' },
    { name: 'UNCLEAR', value: data.unclear_commitments, color: '#d97706' },
  ];

  const kpis = [
    {
      label: 'Companies Analyzed',
      value: data.companies_analyzed,
      icon: Building2,
      color: 'text-blue-600 bg-blue-50',
    },
    {
      label: 'Total Promises',
      value: data.total_promises,
      icon: FileCheck2,
      color: 'text-navy-900 bg-slate-100',
    },
    {
      label: 'Kept Commitments',
      value: data.kept_commitments,
      icon: CheckCircle2,
      color: 'text-emerald-600 bg-emerald-50',
    },
    {
      label: 'Missed Commitments',
      value: data.missed_commitments,
      icon: XCircle,
      color: 'text-rose-600 bg-rose-50',
    },
    {
      label: 'Unclear Commitments',
      value: data.unclear_commitments,
      icon: HelpCircle,
      color: 'text-amber-600 bg-amber-50',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight">
            Accountability Dashboard
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Verified corporate commitment tracking across analyzed annual reports.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border ${
              data.llm_configured
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                : 'bg-blue-50 text-blue-700 border-blue-200'
            }`}
          >
            <span
              className={`w-2 h-2 rounded-full ${
                data.llm_configured ? 'bg-emerald-500' : 'bg-blue-500'
              }`}
            />
            {data.llm_configured ? `Gemini Live (${data.llm_model})` : 'Demo / Hybrid Mode'}
          </span>
          <Link
            to="/results"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-xs font-semibold transition-colors"
          >
            View Scorecard
            <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {/* Fulfilment highlight + KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
        <div className="col-span-2 lg:col-span-1 rounded-2xl bg-gradient-to-br from-navy-900 to-blue-900 text-white p-5 flex flex-col justify-between shadow-sm">
          <div className="text-xs font-medium text-blue-200">Fulfilment Rate*</div>
          <div className="text-3xl font-extrabold tracking-tight mt-2">
            {data.fulfilment_percentage !== null ? `${data.fulfilment_percentage.toFixed(1)}%` : 'N/A'}
          </div>
          <div className="text-[10px] text-blue-200/80 mt-2">Excludes UNCLEAR</div>
        </div>
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${k.color}`}>
                <Icon className="w-4 h-4" />
              </div>
              <div className="text-2xl font-bold text-navy-900 mt-3 tabular-nums">{k.value}</div>
              <div className="text-xs text-slate-500 mt-0.5">{k.label}</div>
            </div>
          );
        })}
      </div>

      {/* Methodology disclosure */}
      <div className="rounded-xl bg-blue-50/70 border border-blue-200/80 px-4 py-3 flex items-start gap-2.5 text-xs text-blue-900">
        <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
        <span>
          <strong>*Methodology Disclosure:</strong> {data.methodology_note}
        </span>
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
          <h2 className="font-bold text-navy-900 text-sm mb-4">Commitments by Category</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_breakdown} margin={{ top: 8, right: 12, left: -12, bottom: 28 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="category"
                  tick={{ fontSize: 10, fill: '#475569' }}
                  angle={-22}
                  textAnchor="end"
                  interval={0}
                />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
                <Bar dataKey="kept" name="KEPT" stackId="a" fill="#059669" radius={[0, 0, 0, 0]} />
                <Bar dataKey="missed" name="MISSED" stackId="a" fill="#dc2626" />
                <Bar dataKey="unclear" name="UNCLEAR" stackId="a" fill="#d97706" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm">
          <h2 className="font-bold text-navy-900 text-sm mb-4">Outcome Distribution</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="45%"
                  innerRadius={56}
                  outerRadius={88}
                  paddingAngle={3}
                >
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Reports */}
      <div className="rounded-2xl bg-white border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="font-bold text-navy-900 text-sm">Recent Analyses</h2>
          <Link to="/history" className="text-xs font-medium text-blue-600 hover:underline">
            View all →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase tracking-wider">
              <tr>
                <th className="px-6 py-3 text-left font-semibold">Company</th>
                <th className="px-6 py-3 text-left font-semibold">Analysis</th>
                <th className="px-4 py-3 text-center font-semibold">Total</th>
                <th className="px-4 py-3 text-center font-semibold">Kept</th>
                <th className="px-4 py-3 text-center font-semibold">Missed</th>
                <th className="px-4 py-3 text-center font-semibold">Unclear</th>
                <th className="px-4 py-3 text-right font-semibold">Fulfilment*</th>
                <th className="px-6 py-3 text-right font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.recent_analyses.map((a) => (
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
                  <td className="px-4 py-3.5 text-center tabular-nums">{a.total_promises}</td>
                  <td className="px-4 py-3.5 text-center font-semibold text-emerald-700 tabular-nums">
                    {a.kept_count}
                  </td>
                  <td className="px-4 py-3.5 text-center font-semibold text-rose-700 tabular-nums">
                    {a.missed_count}
                  </td>
                  <td className="px-4 py-3.5 text-center font-semibold text-amber-700 tabular-nums">
                    {a.unclear_count}
                  </td>
                  <td className="px-4 py-3.5 text-right font-bold text-navy-900 tabular-nums">
                    {a.fulfilment_pct !== null ? `${a.fulfilment_pct.toFixed(1)}%` : '—'}
                  </td>
                  <td className="px-6 py-3.5 text-right">
                    <Link
                      to={`/results/${a.id}`}
                      className="text-xs font-semibold text-blue-600 hover:underline"
                    >
                      Open →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
