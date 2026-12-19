import { AnimatePresence, motion } from "framer-motion";
import { Building2, Calendar, ChevronLeft, ChevronRight, ExternalLink, GraduationCap, MapPin, Search, Sparkles, Timer, Wand2, X } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, EmptyState, ErrorState, Note, PageHeader, Select, SkillChip, Skeleton, SyntheticBadge } from "@/components/ui";
import { useApi, useDebounced } from "@/hooks/useApi";
import { api, qs, type JDAnalysis, type JobCard, type JobDetail, type Page } from "@/lib/api";
import { fmtDate, fmtMoney, localSalary } from "@/lib/format";

interface Filters { locations: string[]; experience_levels: string[]; industries: string[]; roles: string[]; companies: string[]; date_min: string; date_max: string }

export default function JobExplorer() {
  const [q, setQ] = useState("");
  const [f, setF] = useState({ location: "", experience_level: "", industry: "", company: "", role: "", date_from: "", date_to: "", skills: "" });
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState("newest");
  const [open, setOpen] = useState<number | null>(null);
  const [analyzer, setAnalyzer] = useState(false);
  const dq = useDebounced(q);
  const dskills = useDebounced(f.skills);
  const { data: filters } = useApi<Filters>("/api/jobs/filters");
  const { data, error, loading, reload } = useApi<Page<JobCard>>(`/api/jobs${qs({ ...f, skills: dskills, q: dq, page, sort, page_size: 12 })}`);
  const set = (k: keyof typeof f) => (v: string) => { setF((x) => ({ ...x, [k]: v })); setPage(1); };

  return (
    <div>
      <PageHeader eyebrow="Job market" title="Job Market Explorer" subtitle="Search and filter postings. Open one to see what the NLP pipeline extracted — required vs preferred skills, experience, education and responsibilities."
        right={<Button variant="outline" onClick={() => setAnalyzer(true)}><Wand2 size={15} /> Analyze a job description</Button>} />

      <Card className="mb-5 p-4">
        <div className="grid gap-2.5 md:grid-cols-4 xl:grid-cols-8">
          <div className="relative md:col-span-2">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
            <input className="input pl-9" placeholder="Job title or company" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
          </div>
          <Select value={f.role} onChange={set("role")} options={filters?.roles ?? []} placeholder="All roles" />
          <Select value={f.location} onChange={set("location")} options={filters?.locations ?? []} placeholder="Any location" />
          <Select value={f.experience_level} onChange={set("experience_level")} options={filters?.experience_levels ?? []} placeholder="Any level" />
          <Select value={f.industry} onChange={set("industry")} options={filters?.industries ?? []} placeholder="Any industry" />
          <Select value={f.company} onChange={set("company")} options={filters?.companies ?? []} placeholder="Any company" />
          <input className="input" placeholder="Skills: RAG, AWS" value={f.skills} onChange={(e) => set("skills")(e.target.value)} />
        </div>
        <div className="mt-2.5 flex flex-wrap items-center gap-2.5">
          <span className="text-[12px] text-faint">Posted</span>
          <input type="date" className="input h-8 w-auto" value={f.date_from} min={filters?.date_min} max={filters?.date_max} onChange={(e) => set("date_from")(e.target.value)} aria-label="From date" />
          <span className="text-faint">–</span>
          <input type="date" className="input h-8 w-auto" value={f.date_to} min={filters?.date_min} max={filters?.date_max} onChange={(e) => set("date_to")(e.target.value)} aria-label="To date" />
          <div className="ml-auto flex items-center gap-2">
            <span className="text-[12px] text-faint">{data ? `${data.total.toLocaleString()} postings` : ""}</span>
            <Select className="h-8 w-36" value={sort} onChange={(v) => { setSort(v); setPage(1); }} options={[{ value: "newest", label: "Newest" }, { value: "oldest", label: "Oldest" }, { value: "salary", label: "Highest salary" }]} />
            {Object.values(f).some(Boolean) && <Button size="sm" variant="ghost" onClick={() => { setF({ location: "", experience_level: "", industry: "", company: "", role: "", date_from: "", date_to: "", skills: "" }); setQ(""); }}>Clear</Button>}
          </div>
        </div>
      </Card>

      {error ? <ErrorState message={error} onRetry={reload} /> : (
        <>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {loading && !data ? Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-52" />) :
              data?.items.map((j, i) => (
                <motion.button key={j.id} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.02 }}
                  onClick={() => setOpen(j.id)} className="card card-hover flex flex-col p-4 text-left">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="truncate text-[14.5px] font-semibold text-ink">{j.title}</div>
                      <div className="mt-0.5 flex items-center gap-1.5 text-[12.5px] text-muted"><Building2 size={13} />{j.company}</div>
                    </div>
                    {j.is_synthetic && <SyntheticBadge />}
                  </div>
                  <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-[12px] text-faint">
                    <span className="flex items-center gap-1"><MapPin size={12} />{j.location}</span>
                    <span className="flex items-center gap-1"><Timer size={12} />{j.experience_level}{j.min_years != null ? ` · ${j.min_years}+ yrs` : ""}</span>
                    <span className="flex items-center gap-1"><Calendar size={12} />{fmtDate(j.posted_date)}</span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-1">
                    {j.required_skills.slice(0, 6).map((s) => <SkillChip key={s} name={s} tone="required" />)}
                    {j.preferred_skills.slice(0, 3).map((s) => <SkillChip key={s} name={s} tone="preferred" />)}
                  </div>
                  <div className="mt-auto flex items-center justify-between pt-4 text-[12px]">
                    <span className="text-muted">{localSalary(j.salary_min, j.salary_max, j.salary_currency) ?? <span className="text-faint">Salary not listed</span>}</span>
                    <span className="text-faint">{j.role}</span>
                  </div>
                </motion.button>
              ))}
          </div>
          {data && data.total === 0 && <Card><EmptyState title="No postings match these filters" body="Try removing a skill or widening the date range." /></Card>}
          {data && data.pages > 1 && (
            <div className="mt-6 flex items-center justify-center gap-3">
              <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={15} /></Button>
              <span className="num text-[13px] text-muted">Page {page} of {data.pages}</span>
              <Button size="sm" variant="outline" disabled={page >= data.pages} onClick={() => setPage(page + 1)}><ChevronRight size={15} /></Button>
            </div>
          )}
        </>
      )}
      <AnimatePresence>
        {open != null && <JobDrawer id={open} onClose={() => setOpen(null)} />}
        {analyzer && <AnalyzerDrawer onClose={() => setAnalyzer(false)} />}
      </AnimatePresence>
    </div>
  );
}

function Drawer({ onClose, children, title }: { onClose: () => void; children: React.ReactNode; title: React.ReactNode }) {
  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-black/55" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.aside role="dialog" aria-modal className="fixed inset-y-0 right-0 z-50 flex w-full max-w-2xl flex-col border-l border-line bg-sidebar"
        initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }} transition={{ type: "spring", damping: 32, stiffness: 320 }}>
        <div className="flex items-center justify-between border-b border-line px-6 py-4">
          <div className="min-w-0">{title}</div>
          <button onClick={onClose} className="rounded-md p-1.5 text-faint hover:bg-white/5 hover:text-ink" aria-label="Close"><X size={18} /></button>
        </div>
        <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>
      </motion.aside>
    </>
  );
}

function AnalysisView({ required, preferred, experience, education, responsibilities, groups }:
  { required: { name: string; slug?: string; matched?: string }[]; preferred: { name: string; slug?: string; matched?: string }[]; experience?: JDAnalysis["experience"]; education?: JDAnalysis["education"]; responsibilities?: string[]; groups?: Record<string, string[]> }) {
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-primary/25 bg-primary/[0.05] p-4">
          <div className="mb-2.5 flex items-center justify-between"><span className="text-[13px] font-semibold text-[#ddd6fe]">Required skills</span><span className="num text-[12px] text-faint">{required.length}</span></div>
          <div className="flex flex-wrap gap-1.5">{required.map((s) => <SkillChip key={s.name} name={s.name} slug={s.slug} tone="required" />)}{!required.length && <span className="text-[12.5px] text-faint">None detected</span>}</div>
        </div>
        <div className="rounded-xl border border-dashed border-secondary/30 p-4">
          <div className="mb-2.5 flex items-center justify-between"><span className="text-[13px] font-semibold text-[#a5f3fc]">Preferred / nice-to-have</span><span className="num text-[12px] text-faint">{preferred.length}</span></div>
          <div className="flex flex-wrap gap-1.5">{preferred.map((s) => <SkillChip key={s.name} name={s.name} slug={s.slug} tone="preferred" />)}{!preferred.length && <span className="text-[12.5px] text-faint">None detected</span>}</div>
        </div>
      </div>
      {groups && (
        <div>
          <div className="label mb-2">Tools & technologies</div>
          <div className="grid gap-2 sm:grid-cols-2">
            {Object.entries({ Languages: groups.languages, "Frameworks & libraries": groups.frameworks, "Tools & platforms": groups.tools, Concepts: groups.concepts, "Soft skills": groups.soft })
              .filter(([, v]) => v?.length).map(([k, v]) => (
                <div key={k} className="rounded-lg border border-line p-3"><div className="text-[11.5px] text-faint">{k}</div><div className="mt-1 text-[13px] text-[#cbd5e1]">{v.join(", ")}</div></div>
              ))}
          </div>
        </div>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-line p-4">
          <div className="mb-1 flex items-center gap-1.5 text-[12.5px] font-medium text-muted"><Timer size={14} /> Experience</div>
          <div className="text-[14px] text-ink">{experience?.min_years != null ? `${experience.min_years}${experience.max_years ? `–${experience.max_years}` : "+"} years` : "Not specified"}</div>
          {experience?.text && <div className="mt-1 text-[12px] text-faint">“{experience.text}”</div>}
        </div>
        <div className="rounded-lg border border-line p-4">
          <div className="mb-1 flex items-center gap-1.5 text-[12.5px] font-medium text-muted"><GraduationCap size={14} /> Education</div>
          {education?.length ? education.map((e) => <div key={e.level} className="text-[13.5px] text-ink">{e.level}{e.fields.length ? ` · ${e.fields.join(", ")}` : ""}</div>) : <div className="text-[14px] text-ink">Not specified</div>}
        </div>
      </div>
      {!!responsibilities?.length && (
        <div><div className="label mb-2">Responsibilities</div>
          <ul className="space-y-1.5">{responsibilities.map((r) => <li key={r} className="flex gap-2 text-[13.5px] text-[#cbd5e1]"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-primary" />{r}</li>)}</ul>
        </div>
      )}
    </div>
  );
}

function JobDrawer({ id, onClose }: { id: number; onClose: () => void }) {
  const { data, error } = useApi<JobDetail>(`/api/jobs/${id}`);
  const [raw, setRaw] = useState(false);
  return (
    <Drawer onClose={onClose} title={data ? (
      <div><div className="flex items-center gap-2"><span className="truncate text-[16px] font-semibold">{data.title}</span>{data.is_synthetic && <SyntheticBadge />}</div>
        <div className="mt-0.5 text-[12.5px] text-muted">{data.company} · {data.location} · {fmtDate(data.posted_date)}</div></div>) : <Skeleton className="h-6 w-60" />}>
      {error && <ErrorState message={error} />}
      {data && (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-2">
            <Badge>{data.role}</Badge><Badge>{data.experience_level}</Badge>{data.industry && <Badge>{data.industry}</Badge>}
            {data.salary_usd_annual && <Badge color="#86efac">{localSalary(data.salary_min, data.salary_max, data.salary_currency)} · ≈{fmtMoney(data.salary_usd_annual)} USD</Badge>}
            {data.source_url ? <a href={data.source_url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1 text-[12px] text-primary-2 hover:underline">Source <ExternalLink size={12} /></a>
              : <span className="text-[11.5px] text-faint">Source: {data.source}</span>}
          </div>
          <AnalysisView
            required={data.skills.filter((s) => s.requirement === "required").map((s) => ({ name: s.name, slug: s.slug }))}
            preferred={data.skills.filter((s) => s.requirement === "preferred").map((s) => ({ name: s.name, slug: s.slug }))}
            experience={data.analysis.experience} education={data.analysis.education} responsibilities={data.analysis.responsibilities} />
          <div>
            <div className="mb-2 flex items-center justify-between"><div className="label">Extraction evidence</div><button className="text-[12px] text-primary-2 hover:underline" onClick={() => setRaw(!raw)}>{raw ? "Hide" : "Show"} description</button></div>
            <div className="overflow-hidden rounded-lg border border-line">
              <table className="w-full text-[12.5px]">
                <thead className="bg-white/[0.02] text-left text-faint"><tr><th className="px-3 py-2 font-medium">Skill</th><th className="px-3 py-2 font-medium">Matched text</th><th className="px-3 py-2 font-medium">Type</th><th className="px-3 py-2 font-medium">Method</th></tr></thead>
                <tbody className="divide-y divide-line">{data.skills.map((s) => (
                  <tr key={s.name}><td className="px-3 py-1.5 text-ink">{s.name}</td><td className="px-3 py-1.5 font-mono text-[11.5px] text-muted">“{s.matched_text}”</td>
                    <td className="px-3 py-1.5 text-muted">{s.requirement}</td><td className="px-3 py-1.5 text-faint">{s.method}</td></tr>))}</tbody>
              </table>
            </div>
            {raw && <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-lg border border-line bg-bg p-4 font-sans text-[12.5px] leading-relaxed text-muted">{data.description}</pre>}
          </div>
        </div>
      )}
    </Drawer>
  );
}

const SAMPLE = `Senior AI Engineer — Remote

What you'll do:
- Build RAG pipelines over internal documents and evaluate answer quality
- Ship agentic workflows that call internal tools

Requirements:
- 5+ years of experience in software engineering, 2+ with LLMs
- Strong Python and SQL; hands-on with LangChain or LlamaIndex
- Experience with vector databases (pgvector, Pinecone) and Docker
- Bachelor's degree in Computer Science or related field

Nice to have:
- Kubernetes, LLMOps tooling and fine-tuning (LoRA)
- Familiarity with the Model Context Protocol is a plus`;

function AnalyzerDrawer({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState(SAMPLE);
  const [res, setRes] = useState<JDAnalysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const run = async () => {
    setBusy(true); setErr(null);
    try { setRes(await api<JDAnalysis>("/api/jobs/analyze", { method: "POST", json: { text } })); } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };
  return (
    <Drawer onClose={onClose} title={<div><div className="text-[16px] font-semibold">Job description analyzer</div><div className="text-[12.5px] text-muted">Runs the same NLP pipeline used on every posting</div></div>}>
      <textarea className="input min-h-[220px] py-3 font-mono text-[12.5px] leading-relaxed" value={text} onChange={(e) => setText(e.target.value)} aria-label="Job description" />
      <div className="mt-3 flex items-center gap-3"><Button onClick={run} disabled={busy || text.length < 30}><Sparkles size={15} />{busy ? "Analyzing…" : "Extract skills"}</Button>
        {res && <span className="text-[12px] text-faint">{res.tokens} tokens · {res.nlp_backend}</span>}</div>
      {err && <Note tone="warn" className="mt-4">{err}</Note>}
      {res && (
        <div className="mt-6 space-y-6">
          <AnalysisView required={res.skills.filter((s) => s.requirement === "required").map((s) => ({ name: s.skill, slug: s.slug }))}
            preferred={res.skills.filter((s) => s.requirement === "preferred").map((s) => ({ name: s.skill, slug: s.slug }))}
            experience={res.experience} education={res.education} responsibilities={res.responsibilities} groups={res.skill_groups} />
          {!!res.entities.length && <div><div className="label mb-2">Named entities (spaCy)</div><div className="flex flex-wrap gap-1.5">{res.entities.map((e) => <Badge key={e.text + e.label}>{e.text} <span className="text-faint">{e.label}</span></Badge>)}</div></div>}
          <div className="overflow-hidden rounded-lg border border-line">
            <table className="w-full text-[12.5px]"><thead className="bg-white/[0.02] text-left text-faint"><tr><th className="px-3 py-2 font-medium">Skill</th><th className="px-3 py-2 font-medium">Evidence</th><th className="px-3 py-2 font-medium">Method</th><th className="px-3 py-2 font-medium">Conf.</th></tr></thead>
              <tbody className="divide-y divide-line">{res.skills.map((s) => (<tr key={s.skill}><td className="px-3 py-1.5 text-ink">{s.skill}</td><td className="px-3 py-1.5 text-muted">{s.sentence ? `…${s.sentence.slice(0, 70)}…` : `“${s.matched_text}”`}</td><td className="px-3 py-1.5 text-faint">{s.method}</td><td className="num px-3 py-1.5 text-faint">{s.confidence.toFixed(2)}</td></tr>))}</tbody></table>
          </div>
        </div>
      )}
    </Drawer>
  );
}
