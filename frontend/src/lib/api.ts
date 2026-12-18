export const TOKEN_KEY = "skillgraph.token";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const BASE = import.meta.env.VITE_API_URL ?? "";

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = { ...(init.headers as Record<string, string>) };
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) headers.Authorization = `Bearer ${token}`;
  let body = init.body;
  if (init.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(init.json);
  }
  const res = await fetch(BASE + path, { ...init, headers, body });
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      /* not json */
    }
    throw new ApiError(res.status, msg || `Request failed (${res.status})`);
  }
  const ct = res.headers.get("content-type") ?? "";
  return (ct.includes("application/json") ? res.json() : res.text()) as Promise<T>;
}

export const qs = (o: Record<string, unknown>) => {
  const p = new URLSearchParams();
  Object.entries(o).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "" && !(Array.isArray(v) && v.length === 0))
      p.set(k, Array.isArray(v) ? v.join(",") : String(v));
  });
  const s = p.toString();
  return s ? `?${s}` : "";
};

/* ------------------------------------------------------------------ types */
export interface SkillCard {
  name: string; slug: string; category: string; domain: string; kind: string; level: number;
  description: string | null; total_mentions: number; posting_share: number; recent_share: number;
  growth_rate: number | null; trend_label: string | null; emerging_score: number; demand_score: number;
  salary_premium: number | null; sparkline: number[];
}
export interface TrendRow extends SkillCard {
  yoy_growth: number | null; trend_pvalue: number | null; monthly_growth_pct: number | null;
  previous_share: number | null; recent_mentions: number | null; role_breadth: number | null;
  role_breadth_prev: number | null; industries: number | null;
}
export interface HistPoint { period: string; share: number; rolling: number; mentions: number; required: number; postings: number }
export interface FcPoint { period: string; horizon: number; predicted: number; lower: number; upper: number; model: string }
export interface Windows { recent: string[]; previous: string[]; year_ago: string[]; trend: string[] }

export interface Overview {
  kpis: { key: string; label: string; value: number | string; change: number | null; change_label: string }[];
  demand_trends: { skill: string; slug: string; points: { period: string; share: number; rolling: number }[] }[];
  top_skills: SkillCard[]; emerging: SkillCard[];
  radar: { domain: string; emerging: number; demand: number; growth: number; leaders: string[] }[];
  role_distribution: { role: string; count: number; share: number; growth: number | null }[];
  category_distribution: { category: string; mentions: number; color: string }[];
  salary_vs_demand: { skill: string; slug: string; category: string; share: number; median_salary: number; premium: number; n: number }[];
  monthly_volume: { period: string; postings: number }[];
  windows: Windows;
  provenance: { synthetic: number; real: number; sources: Record<string, number>; generated_at: string; date_range: string[] };
}

export interface JobCard {
  id: number; title: string; role: string; company: string; industry: string | null; location: string;
  country: string | null; remote: boolean; experience_level: string | null; min_years: number | null;
  salary_min: number | null; salary_max: number | null; salary_currency: string | null; salary_usd_annual: number | null;
  posted_date: string; source: string; source_url: string | null; is_synthetic: boolean;
  required_skills: string[]; preferred_skills: string[];
}
export interface Page<T> { items: T[]; total: number; page: number; page_size: number; pages: number }

export interface ExtractedSkill {
  skill: string; category: string; kind: string; requirement: string; section?: string; matched_text: string;
  method: string; confidence: number; sentence?: string; slug?: string; recent_share?: number;
  growth_rate?: number | null; trend_label?: string | null;
}
export interface JDAnalysis {
  skills: ExtractedSkill[]; required_skills: string[]; preferred_skills: string[];
  skill_groups: Record<string, string[]>;
  experience: { min_years: number | null; max_years: number | null; text: string | null };
  education: { level: string; fields: string[]; text: string }[];
  responsibilities: string[]; entities: { text: string; label: string }[]; tokens: number; nlp_backend: string;
}
export interface JobDetail extends JobCard {
  description: string; cluster_id: number | null;
  skills: { name: string; slug: string; category: string; requirement: string; matched_text: string; method: string; confidence: number }[];
  analysis: { experience?: JDAnalysis["experience"]; education?: JDAnalysis["education"]; responsibilities?: string[] };
}

export interface RoleSkill { skill: string; prevalence: number; count: number; required_ratio: number; tier: string; have?: boolean }
export interface Role {
  name: string; slug: string; description: string; posting_count: number; share: number; growth_rate: number | null;
  median_salary_usd: number | null; top_skills: string[]; related_roles: { role: string; similarity: number }[];
}
export interface Recommendation {
  skill: string; slug: string; category: string; priority: "High" | "Medium" | "Low"; score: number; title: string;
  reason: string; related_roles: { role: string; prevalence: number }[]; learning_sequence: string[];
  evidence: {
    role_prevalence: number; required_ratio: number; tier: string; market_share: number; growth_rate: number | null;
    window: string; trend_label: string; emerging_score: number; salary_premium: number | null;
    salary_premium_ci: [number, number] | null; salary_n: number;
  };
}
export interface RecResult {
  role: string; recognized_skills: string[]; unrecognized_skills: string[]; coverage: number; matched: string[];
  recommendations: Recommendation[]; projects: { title: string; reason: string; skills: string[]; priority: string }[];
  disclaimer: string; method: string;
}
