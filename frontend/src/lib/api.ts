import type {
  Analysis,
  AnalysisDetail,
  Company,
  DashboardData,
  PromiseItem,
  PromiseStatus,
  Report,
  User,
} from './types';

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') || '';

export function getToken(): string | null {
  return localStorage.getItem('promise_ai_token');
}

export function setToken(token: string | null) {
  if (token) {
    localStorage.setItem('promise_ai_token', token);
  } else {
    localStorage.removeItem('promise_ai_token');
  }
}

export function getStoredUser(): User | null {
  try {
    const raw = localStorage.getItem('promise_ai_user');
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

export function setStoredUser(user: User | null) {
  if (user) {
    localStorage.setItem('promise_ai_user', JSON.stringify(user));
  } else {
    localStorage.removeItem('promise_ai_user');
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    try {
      const err = await resp.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  if (resp.status === 204) return undefined as T;
  return resp.json() as Promise<T>;
}

export const api = {
  health: () =>
    request<{ status: string; app: string; version: string; llm_configured: boolean; llm_model: string | null }>(
      '/api/health'
    ),

  register: (payload: { email: string; password: string; full_name: string; organization?: string }) =>
    request<{ access_token: string; user: User }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getDashboard: () => request<DashboardData>('/api/dashboard'),

  listCompanies: () => request<Company[]>('/api/companies'),

  createCompany: (payload: { name: string; ticker?: string; sector?: string; description?: string }) =>
    request<Company>('/api/companies', { method: 'POST', body: JSON.stringify(payload) }),

  listReports: (companyId?: number) =>
    request<Report[]>(companyId ? `/api/reports?company_id=${companyId}` : '/api/reports'),

  uploadReport: (companyId: number, fiscalYear: number, title: string, file: File) => {
    const fd = new FormData();
    fd.append('company_id', String(companyId));
    fd.append('fiscal_year', String(fiscalYear));
    fd.append('title', title);
    fd.append('file', file);
    return request<Report>('/api/reports/upload', { method: 'POST', body: fd });
  },

  listAnalyses: () => request<Analysis[]>('/api/analyses'),

  getDemoAnalysis: () => request<AnalysisDetail>('/api/analyses/demo'),

  getAnalysis: (id: number) => request<AnalysisDetail>(`/api/analyses/${id}`),

  createAnalysis: (
    payload: { company_id: number; baseline_report_id: number; outcome_report_id: number; title?: string },
    sync = false
  ) =>
    request<Analysis>(`/api/analyses${sync ? '?sync=true' : ''}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteAnalysis: (id: number) =>
    request<void>(`/api/analyses/${id}`, { method: 'DELETE' }),

  getPromise: (id: number) => request<PromiseItem>(`/api/promises/${id}`),

  searchPromises: (params: { analysis_id?: number; status?: string; category?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params.analysis_id) sp.set('analysis_id', String(params.analysis_id));
    if (params.status) sp.set('status', params.status);
    if (params.category) sp.set('category', params.category);
    if (params.q) sp.set('q', params.q);
    return request<PromiseItem[]>(`/api/promises?${sp.toString()}`);
  },

  reviewPromise: (
    id: number,
    payload: { human_flagged: boolean; human_override_status: PromiseStatus | null; human_notes: string }
  ) =>
    request<PromiseItem>(`/api/promises/${id}/review`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  csvExportUrl: (analysisId: number) => `${API_BASE}/api/analyses/${analysisId}/export/csv`,
  pdfExportUrl: (analysisId: number) => `${API_BASE}/api/analyses/${analysisId}/export/pdf`,
  reportDownloadUrl: (reportId: number) => `${API_BASE}/api/reports/${reportId}/download`,
};
