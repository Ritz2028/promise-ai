export type PromiseStatus = 'KEPT' | 'MISSED' | 'UNCLEAR';

export interface User {
  id: number;
  email: string;
  full_name: string;
  organization: string;
  role: string;
  created_at: string;
}

export interface Company {
  id: number;
  name: string;
  ticker: string;
  sector: string;
  description: string;
  is_demo: boolean;
  created_at: string;
}

export interface Report {
  id: number;
  company_id: number;
  title: string;
  fiscal_year: number;
  filename: string;
  file_size_bytes: number;
  page_count: number;
  used_ocr: boolean;
  is_demo: boolean;
  uploaded_at: string;
}

export interface EvidenceItem {
  excerpt: string;
  page: number;
  report_title?: string;
  score: number;
  match_type?: string;
}

export interface PromiseItem {
  id: number;
  analysis_id: number;
  original_statement: string;
  category: string;
  target_metric: string;
  target_value: string;
  target_numeric: number | null;
  target_unit: string;
  baseline_value: string;
  baseline_scope: string;
  deadline: string;
  reporting_year: number | null;
  source_page: number;
  extraction_confidence: number;
  status: PromiseStatus;
  effective_status: PromiseStatus;
  actual_value: string;
  actual_numeric: number | null;
  actual_unit: string;
  actual_scope: string;
  evidence_excerpt: string;
  evidence_page: number | null;
  evidence_report_title: string;
  all_evidence_json: EvidenceItem[];
  explanation: string;
  verification_confidence: number;
  comparison_notes: Record<string, unknown>;
  human_flagged: boolean;
  human_override_status: PromiseStatus | null;
  human_notes: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
}

export interface Analysis {
  id: number;
  company_id: number;
  company_name: string;
  company_ticker: string;
  company_sector: string;
  baseline_report_id: number;
  outcome_report_id: number;
  baseline_year: number | null;
  outcome_year: number | null;
  baseline_title: string;
  outcome_title: string;
  title: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  current_stage: string;
  progress: number;
  error_message: string;
  engine_mode: string;
  is_demo: boolean;
  total_promises: number;
  kept_count: number;
  missed_count: number;
  unclear_count: number;
  fulfilment_pct: number | null;
  summary: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
  completed_at: string | null;
}

export interface AnalysisDetail extends Analysis {
  promises: PromiseItem[];
}

export interface CategoryStat {
  category: string;
  kept: number;
  missed: number;
  unclear: number;
  total: number;
  fulfilment_pct: number | null;
}

export interface CompanyScorecard {
  company_id: number;
  name: string;
  ticker: string;
  sector: string;
  is_demo: boolean;
  analyses_count: number;
  total_promises: number;
  kept: number;
  missed: number;
  unclear: number;
  fulfilment_pct: number | null;
}

export interface DashboardData {
  companies_analyzed: number;
  total_analyses: number;
  total_promises: number;
  kept_commitments: number;
  missed_commitments: number;
  unclear_commitments: number;
  fulfilment_percentage: number | null;
  methodology_note: string;
  llm_configured: boolean;
  llm_model: string;
  category_breakdown: CategoryStat[];
  recent_analyses: Analysis[];
  company_scorecards: CompanyScorecard[];
}
