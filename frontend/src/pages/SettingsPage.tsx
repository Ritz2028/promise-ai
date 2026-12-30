import { useEffect, useState } from 'react';
import { KeyRound, Shield, Server } from 'lucide-react';
import { api } from '../lib/api';

export function SettingsPage() {
  const [health, setHealth] = useState<{
    status: string;
    app: string;
    version: string;
    llm_configured: boolean;
    llm_model: string | null;
  } | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
  }, []);

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Settings & System Status</h1>
        <p className="text-sm text-slate-500 mt-1">
          Runtime configuration, AI provider connectivity, and security controls.
        </p>
      </div>

      <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
          <Server className="w-4 h-4 text-blue-600" />
          Backend Health
        </div>
        <div className="grid sm:grid-cols-3 gap-4 text-xs">
          <div className="rounded-xl bg-slate-50 p-4 border border-slate-100">
            <div className="text-slate-500">API Status</div>
            <div className="font-bold text-emerald-700 mt-1 uppercase">
              {health?.status || 'checking...'}
            </div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 border border-slate-100">
            <div className="text-slate-500">Version</div>
            <div className="font-bold text-navy-900 mt-1">{health?.version || '—'}</div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 border border-slate-100">
            <div className="text-slate-500">Primary LLM</div>
            <div className="font-bold text-navy-900 mt-1">
              {health?.llm_configured ? health.llm_model : 'Demo / Rule Fallback'}
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
          <KeyRound className="w-4 h-4 text-violet-600" />
          Gemini API Configuration
        </div>
        <p className="text-xs text-slate-600 leading-relaxed">
          PROMISE.AI reads <code className="px-1.5 py-0.5 rounded bg-slate-100">GEMINI_API_KEY</code>{' '}
          strictly from server environment variables. Never paste API keys into client-side code or
          commit <code className="px-1.5 py-0.5 rounded bg-slate-100">.env</code> files to Git.
          When no key is set, the built-in deterministic fallback and precomputed illustrative demo
          operate seamlessly.
        </p>
      </div>

      <div className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
          <Shield className="w-4 h-4 text-emerald-600" />
          Security Controls Active
        </div>
        <ul className="text-xs text-slate-600 space-y-1.5 list-disc list-inside">
          <li>Salted scrypt password hashing & signed HS256 JWT authentication.</li>
          <li>Strict PDF extension, magic-header, and 25 MB size validation.</li>
          <li>Per-IP sliding-window API rate limiting middleware.</li>
          <li>Explicit UNCLEAR handling when evidence, baselines, or units are non-comparable.</li>
        </ul>
      </div>
    </div>
  );
}
