import { motion } from "framer-motion";
import { FileText, FolderGit2, Loader2, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Card, CardHeader, ErrorState, Meter, Note, PageHeader, Segmented, Select, SkillChip, SyntheticBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api, type Role, type RoleSkill } from "@/lib/api";
import { fmtPct } from "@/lib/format";

interface ResumeRes {
  extracted: { skills: { skill: string; category: string; kind: string; method: string; matched_text: string; confidence: number }[]; skill_groups: Record<string, string[]>;
    experience_years: number | null; projects: { title: string; text: string; skills: string[] }[]; education: { level: string; fields: string[] }[] };
  target_role: string; match_score: number; score_breakdown: { required_coverage: number; optional_coverage: number; semantic: { cosine: number; relative: number } | null };
  matching_skills: string[]; missing_required: RoleSkill[]; missing_preferred: RoleSkill[];
  recommended_technologies: { skill: string; priority: string; reason: string }[];
  role_compatibility: { role: string; score: number; required_coverage: number; optional_coverage: number }[];
  similar_jobs: { id: number; title: string; company: string; location: string; similarity: number; skill_overlap: string[]; missing: string[]; is_synthetic: boolean }[];
  semantic_backend: string | null; nlp_backend: string; disclaimer: string; method: string;
}

const SAMPLE = `Priya Sharma — Data Analyst
Summary: 3 years of experience turning data into decisions.

Skills: Python, SQL, Pandas, Excel, Power BI, Tableau, Sci-kit Learn, statistics, Git

Experience
Data Analyst, Northwind Commerce — Jan 2022 - Present
- Built Power BI dashboards and automated SQL reporting for 40 stakeholders
- Ran A/B testing analysis for pricing experiments using Python

Projects
Customer churn model
- Logistic regression and random forest in scikit-learn with feature engineering; deployed with FastAPI
Sales forecasting
- Time series forecasting with Prophet and pandas

Education
B.Tech in Computer Science, 2021`;

export default function GapAnalyzer() {
  const { data: roles } = useApi<Role[]>("/api/career/roles");
  const [mode, setMode] = useState<"upload" | "paste">("upload");
  const [text, setText] = useState(SAMPLE);
  const [role, setRole] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [res, setRes] = useState<ResumeRes | null>(null);
  const [drag, setDrag] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const run = async () => {
    setBusy(true); setErr(null);
    try {
      if (mode === "upload") {
        if (!file) throw new Error("Choose a PDF or DOCX resume first.");
        const fd = new FormData(); fd.append("file", file); if (role) fd.append("target_role", role);
        setRes(await api<ResumeRes>("/api/resume/upload", { method: "POST", body: fd }));
      } else {
        setRes(await api<ResumeRes>("/api/resume/analyze", { method: "POST", json: { text, target_role: role || null } }));
      }
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <div>
      <PageHeader eyebrow="Resume intelligence" title="Resume Skill Gap Analyzer"
        subtitle="Upload a resume. SkillGraph extracts skills, experience and projects with the same NLP pipeline used on job postings, then compares them with what employers ask for." />
      <div className="grid gap-5 xl:grid-cols-[1fr_1.35fr]">
        <Card className="h-fit p-5">
          <div className="mb-4 flex items-center justify-between"><Segmented value={mode} onChange={setMode} options={[{ value: "upload", label: "Upload file" }, { value: "paste", label: "Paste text" }]} /></div>
          {mode === "upload" ? (
            <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) setFile(f); }}
              onClick={() => input.current?.click()} role="button" tabIndex={0} onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
              className={`grid cursor-pointer place-items-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${drag ? "border-primary bg-primary/10" : "border-line-2 hover:border-primary/50"}`}>
              <input ref={input} type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={(e) => e.target.files?.[0] && setFile(e.target.files[0])} />
              {file ? <><FileText size={28} className="text-primary-2" /><div className="mt-3 text-[14px] font-medium">{file.name}</div><div className="text-[12px] text-faint">{(file.size / 1024).toFixed(0)} KB · click to change</div></>
                : <><UploadCloud size={28} className="text-faint" /><div className="mt-3 text-[14px] font-medium">Drop your resume here</div><div className="text-[12px] text-faint">PDF, DOCX or TXT · max 5 MB</div></>}
            </div>
          ) : <textarea className="input min-h-[300px] py-3 font-mono text-[12px] leading-relaxed" value={text} onChange={(e) => setText(e.target.value)} aria-label="Resume text" />}
          <div className="mt-4"><div className="label mb-1.5">Target role</div>
            <Select value={role} onChange={setRole} options={(roles ?? []).map((r) => r.name)} placeholder="Best match (auto)" /></div>
          <button onClick={run} disabled={busy} className="mt-4 inline-flex h-10 w-full items-center justify-center gap-2 rounded-lg bg-primary text-sm font-medium text-white transition hover:bg-[#7c4ff0] disabled:opacity-50">
            {busy ? <><Loader2 size={16} className="animate-spin" /> Analyzing…</> : "Analyze resume"}</button>
          {err && <Note tone="warn" className="mt-4">{err}</Note>}
          <p className="mt-4 text-[11.5px] leading-relaxed text-faint">Files are parsed on the server and the analysis is saved to your workspace. Scanned image PDFs need OCR first.</p>
        </Card>

        {!res ? (
          <Card className="grid place-items-center p-10 text-center">
            <div><div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-2xl border border-line bg-sidebar"><FileText size={20} className="text-primary-2" /></div>
              <div className="font-medium">Your gap analysis will appear here</div>
              <p className="mt-1 max-w-sm text-[13px] text-muted">Match score, missing required and preferred skills, role compatibility and the most similar postings.</p></div>
          </Card>
        ) : (
          <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="space-y-5">
            <Card className="p-5">
              <div className="flex flex-wrap items-center gap-6">
                <div className="relative grid h-32 w-32 place-items-center">
                  <svg viewBox="0 0 120 120" className="absolute inset-0 -rotate-90"><circle cx="60" cy="60" r="52" stroke="rgb(148 163 184 / 0.12)" strokeWidth="10" fill="none" />
                    <motion.circle cx="60" cy="60" r="52" stroke="#8b5cf6" strokeWidth="10" fill="none" strokeLinecap="round" strokeDasharray={2 * Math.PI * 52}
                      initial={{ strokeDashoffset: 2 * Math.PI * 52 }} animate={{ strokeDashoffset: 2 * Math.PI * 52 * (1 - res.match_score / 100) }} transition={{ duration: 1 }} /></svg>
                  <div className="text-center"><div className="num font-display text-[28px] font-semibold">{res.match_score.toFixed(0)}%</div><div className="text-[11px] text-faint">match</div></div>
                </div>
                <div className="min-w-[220px] flex-1 space-y-2.5">
                  <div className="text-[16px] font-semibold">{res.target_role}</div>
                  {[["Required-skill coverage", res.score_breakdown.required_coverage], ["Optional-skill coverage", res.score_breakdown.optional_coverage],
                    ...(res.score_breakdown.semantic ? [["Semantic similarity", res.score_breakdown.semantic.relative * 100]] : [])].map(([l, v]) => (
                    <div key={l as string}><div className="flex justify-between text-[12px] text-muted"><span>{l}</span><span className="num">{fmtPct(v as number, 0)}</span></div><Meter value={v as number} className="mt-1" /></div>))}
                </div>
              </div>
              <Note className="mt-4">{res.disclaimer}</Note>
            </Card>
            <div className="grid gap-5 md:grid-cols-2">
              <Card className="p-5"><div className="mb-2.5 text-[13.5px] font-semibold">Matching skills <span className="num text-faint">{res.matching_skills.length}</span></div>
                <div className="flex flex-wrap gap-1.5">{res.matching_skills.map((s) => <SkillChip key={s} name={s} tone="have" />)}</div></Card>
              <Card className="p-5"><div className="mb-2.5 text-[13.5px] font-semibold">Missing required <span className="num text-faint">{res.missing_required.length}</span></div>
                <div className="flex flex-wrap gap-1.5">{res.missing_required.map((s) => <SkillChip key={s.skill} name={`${s.skill} · ${s.prevalence.toFixed(0)}%`} tone="missing" />)}{!res.missing_required.length && <span className="text-[12.5px] text-muted">None — strong core coverage.</span>}</div>
                <div className="mb-2 mt-4 text-[13.5px] font-semibold">Missing preferred <span className="num text-faint">{res.missing_preferred.length}</span></div>
                <div className="flex flex-wrap gap-1.5">{res.missing_preferred.slice(0, 12).map((s) => <SkillChip key={s.skill} name={s.skill} tone="preferred" />)}</div></Card>
            </div>
            <Card><CardHeader title="Recommended technologies" subtitle="Ranked by role prevalence, market growth and prerequisite readiness" />
              <ul className="divide-y divide-line px-5 pb-2 pt-2">{res.recommended_technologies.map((r) => (
                <li key={r.skill} className="py-3"><div className="flex items-center gap-2"><span className="font-medium">{r.skill}</span><span className="rounded bg-white/5 px-1.5 text-[11px] text-muted">{r.priority}</span></div><p className="mt-1 text-[12.5px] leading-relaxed text-muted">{r.reason}</p></li>))}</ul></Card>
            <div className="grid gap-5 md:grid-cols-2">
              <Card><CardHeader title="Role compatibility" subtitle="Same scoring applied to every role" />
                <ul className="space-y-2 px-5 pb-4 pt-3">{res.role_compatibility.map((r) => (
                  <li key={r.role}><div className="flex justify-between text-[12.5px]"><span className={r.role === res.target_role ? "font-medium text-ink" : "text-muted"}>{r.role}</span><span className="num text-faint">{r.score.toFixed(0)}%</span></div><Meter value={r.score} className="mt-1" color={r.role === res.target_role ? "#8b5cf6" : "#475569"} /></li>))}</ul></Card>
              <Card><CardHeader title="Extracted from your resume" subtitle={`${res.nlp_backend}${res.semantic_backend ? ` · ${res.semantic_backend}` : ""}`} />
                <div className="space-y-3 px-5 pb-5 pt-3 text-[12.5px]">
                  <div className="flex gap-6"><div><div className="label">Experience</div><div className="num mt-0.5 text-[15px]">{res.extracted.experience_years != null ? `${res.extracted.experience_years} yrs` : "—"}</div></div>
                    <div><div className="label">Education</div><div className="mt-0.5 text-[13px]">{res.extracted.education.map((e) => e.level).join(", ") || "—"}</div></div></div>
                  {Object.entries(res.extracted.skill_groups).filter(([, v]) => v.length).map(([k, v]) => <div key={k}><span className="capitalize text-faint">{k}: </span><span className="text-[#cbd5e1]">{v.join(", ")}</span></div>)}
                  {res.extracted.skills.some((s) => s.method === "normalized" || s.method === "semantic") && (
                    <div className="text-faint">Normalised: {res.extracted.skills.filter((s) => s.method === "normalized" || s.method === "semantic").map((s) => `“${s.matched_text}” → ${s.skill}`).join(", ")}</div>)}
                  {res.extracted.projects.length > 0 && <div><div className="label mb-1.5 flex items-center gap-1"><FolderGit2 size={12} /> Projects</div>
                    {res.extracted.projects.map((p) => <div key={p.title} className="mb-1.5"><span className="text-ink">{p.title}</span>{p.skills.length > 0 && <span className="text-faint"> — {p.skills.join(", ")}</span>}</div>)}</div>}
                </div></Card>
            </div>
            {res.similar_jobs.length > 0 && (
              <Card><CardHeader title="Most similar postings" subtitle="Cosine similarity between your resume and posting embeddings" />
                <ul className="divide-y divide-line px-5 pb-2 pt-1">{res.similar_jobs.map((j) => (
                  <li key={j.id} className="py-3 text-[12.5px]"><div className="flex items-center justify-between"><span className="flex items-center gap-2 font-medium text-ink">{j.title} <span className="font-normal text-faint">· {j.company}</span>{j.is_synthetic && <SyntheticBadge />}</span><span className="num text-muted">{(j.similarity * 100).toFixed(0)}%</span></div>
                    <div className="mt-1 text-faint">Missing: {j.missing.slice(0, 6).join(", ") || "nothing"}</div></li>))}</ul></Card>
            )}
            <div className="text-right"><Link to="/app/assistant" className="text-[13px] text-primary-2 hover:underline">Turn this into a learning plan →</Link></div>
          </motion.div>
        )}
      </div>
      {err && !res && <div className="hidden"><ErrorState message={err} /></div>}
    </div>
  );
}
