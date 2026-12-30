import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Building2, FileUp, Sparkles } from 'lucide-react';
import { api } from '../lib/api';
import type { Company } from '../lib/types';

export function UploadPage() {
  const navigate = useNavigate();
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companyMode, setCompanyMode] = useState<'new' | 'existing'>('new');
  const [selectedCompanyId, setSelectedCompanyId] = useState<number | ''>('');
  const [companyName, setCompanyName] = useState('');
  const [sector, setSector] = useState('Retail & Consumer');
  const [baselineYear, setBaselineYear] = useState(2023);
  const [outcomeYear, setOutcomeYear] = useState(2025);
  const [baselineFile, setBaselineFile] = useState<File | null>(null);
  const [outcomeFile, setOutcomeFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.listCompanies().then((list) => {
      setCompanies(list);
      if (list.length > 0) setSelectedCompanyId(list[0].id);
    });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (!baselineFile || !outcomeFile) {
      setError('Please select both the older baseline PDF and the newer outcome PDF.');
      return;
    }
    setSubmitting(true);
    try {
      let cid: number;
      if (companyMode === 'new') {
        if (!companyName.trim()) {
          throw new Error('Please enter a company name.');
        }
        const created = await api.createCompany({ name: companyName.trim(), sector });
        cid = created.id;
      } else {
        if (!selectedCompanyId) throw new Error('Please select a company.');
        cid = Number(selectedCompanyId);
      }

      const baseReport = await api.uploadReport(
        cid,
        baselineYear,
        `FY${baselineYear} Annual Report`,
        baselineFile
      );
      const outReport = await api.uploadReport(
        cid,
        outcomeYear,
        `FY${outcomeYear} Annual Report`,
        outcomeFile
      );
      const analysis = await api.createAnalysis({
        company_id: cid,
        baseline_report_id: baseReport.id,
        outcome_report_id: outReport.id,
        title: `FY${baselineYear} Commitments vs FY${outcomeYear} Outcomes`,
      });
      navigate(`/processing/${analysis.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Upload Annual Reports</h1>
        <p className="text-sm text-slate-500 mt-1">
          Upload two PDF annual reports from the same company to extract promises and verify reported outcomes.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="rounded-2xl bg-white border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
        {/* Company section */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
              <Building2 className="w-4 h-4 text-blue-600" />
              Company Profile
            </h2>
            <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setCompanyMode('new')}
                className={`px-3 py-1 rounded-md font-medium ${companyMode === 'new' ? 'bg-white shadow-sm text-navy-900' : 'text-slate-500'}`}
              >
                New Company
              </button>
              <button
                type="button"
                onClick={() => setCompanyMode('existing')}
                className={`px-3 py-1 rounded-md font-medium ${companyMode === 'existing' ? 'bg-white shadow-sm text-navy-900' : 'text-slate-500'}`}
              >
                Existing
              </button>
            </div>
          </div>

          {companyMode === 'new' ? (
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Company Name</label>
                <input
                  type="text"
                  required
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="e.g. Acme Industrial Corp"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Sector</label>
                <select
                  value={sector}
                  onChange={(e) => setSector(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
                >
                  <option>Retail & Consumer</option>
                  <option>Technology & Cloud</option>
                  <option>Energy & Utilities</option>
                  <option>Manufacturing & Industrial</option>
                  <option>Financial Services</option>
                  <option>Healthcare & Life Sciences</option>
                </select>
              </div>
            </div>
          ) : (
            <select
              value={selectedCompanyId}
              onChange={(e) => setSelectedCompanyId(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
            >
              {companies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.sector})
                </option>
              ))}
            </select>
          )}
        </div>

        {/* File uploads */}
        <div className="grid sm:grid-cols-2 gap-5 pt-2 border-t border-slate-100">
          <div className="space-y-3">
            <label className="block text-xs font-bold text-slate-700">
              1. Older Report (Commitments)
            </label>
            <input
              type="number"
              value={baselineYear}
              onChange={(e) => setBaselineYear(Number(e.target.value))}
              min={1990}
              max={2050}
              className="w-28 px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
              aria-label="Baseline fiscal year"
            />
            <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 hover:border-blue-500 bg-slate-50 p-6 cursor-pointer transition-colors text-center">
              <FileUp className="w-6 h-6 text-blue-600 mb-2" />
              <span className="text-xs font-semibold text-navy-900">
                {baselineFile ? baselineFile.name : 'Choose FY Baseline PDF'}
              </span>
              <span className="text-[11px] text-slate-500 mt-1">PDF up to 25 MB</span>
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="sr-only"
                onChange={(e) => setBaselineFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          <div className="space-y-3">
            <label className="block text-xs font-bold text-slate-700">
              2. Newer Report (Reported Outcomes)
            </label>
            <input
              type="number"
              value={outcomeYear}
              onChange={(e) => setOutcomeYear(Number(e.target.value))}
              min={1990}
              max={2050}
              className="w-28 px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold"
              aria-label="Outcome fiscal year"
            />
            <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 hover:border-violet-500 bg-slate-50 p-6 cursor-pointer transition-colors text-center">
              <FileUp className="w-6 h-6 text-violet-600 mb-2" />
              <span className="text-xs font-semibold text-navy-900">
                {outcomeFile ? outcomeFile.name : 'Choose FY Outcome PDF'}
              </span>
              <span className="text-[11px] text-slate-500 mt-1">PDF up to 25 MB</span>
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="sr-only"
                onChange={(e) => setOutcomeFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
        </div>

        {error && (
          <div className="rounded-lg bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs text-rose-700">
            {error}
          </div>
        )}

        <div className="flex items-center justify-between pt-2">
          <button
            type="button"
            onClick={() => navigate('/results')}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-navy-900"
          >
            <Sparkles className="w-3.5 h-3.5 text-violet-600" />
            Or inspect preloaded NOVA RETAIL demo
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-sm transition-colors disabled:opacity-60"
          >
            {submitting ? 'Uploading & Starting...' : 'Start Verification Pipeline'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </form>
    </div>
  );
}
