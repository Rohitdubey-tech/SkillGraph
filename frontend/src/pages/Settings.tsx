import { Check, Database } from "lucide-react";
import { Fragment, useState } from "react";
import SkillPicker from "@/components/SkillPicker";
import { Button, Card, CardHeader, Note, PageHeader, Select, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useAuth } from "@/hooks/useAuth";
import type { Role } from "@/lib/api";
import { fmtInt } from "@/lib/format";

interface Meta {
  report: { generated_at: string; sources: Record<string, number>; synthetic_postings: number; real_postings: number; date_range: string[]; taxonomy_size: number;
    unique_skills: number; job_skill_links: number; embedding_backend: string; nlp: string; runtime_seconds: number;
    graph: { nodes: number; edges: number; prerequisite_links: number }; windows: { recent: string[]; previous: string[] };
    reference_datasets?: { dataset: string; source_url: string; license: string; attribution: string; rows: number; occupations: number; examples_total: number; examples_mapped: number; skills_covered: number }[] };
  keywords: { novel_candidates: { term: string; recent_df: number; previous_df: number; growth: number }[] };
}

export default function Settings() {
  const { user, profile, saveProfile } = useAuth();
  const { data: roles } = useApi<Role[]>("/api/career/roles");
  const { data: meta } = useApi<Meta>("/api/meta/pipeline");
  const [form, setForm] = useState({ headline: profile?.headline ?? "", location: profile?.location ?? "", experience_years: profile?.experience_years?.toString() ?? "", target_role: profile?.target_role ?? "" });
  const [skills, setSkills] = useState<string[]>(profile?.skills ?? []);
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const save = async () => {
    setErr(null);
    try {
      await saveProfile({ headline: form.headline || null, location: form.location || null, experience_years: form.experience_years ? +form.experience_years : null, target_role: form.target_role || null, skills });
      setSaved(true); setTimeout(() => setSaved(false), 2000);
    } catch (e) { setErr((e as Error).message); }
  };
  const r = meta?.report;
  return (
    <div>
      <PageHeader eyebrow="Workspace" title="Settings" subtitle="Your profile powers personalised recommendations. Data provenance shows exactly where every number comes from." />
      <div className="grid gap-5 xl:grid-cols-2">
        <Card>
          <CardHeader title="Profile" subtitle={user?.email} />
          <div className="space-y-4 p-5">
            <label className="block"><span className="label mb-1.5 block">Headline</span><input className="input" value={form.headline} onChange={(e) => setForm({ ...form, headline: e.target.value })} placeholder="e.g. Data analyst moving into ML" /></label>
            <div className="grid grid-cols-2 gap-3">
              <label className="block"><span className="label mb-1.5 block">Location</span><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></label>
              <label className="block"><span className="label mb-1.5 block">Years of experience</span><input className="input" type="number" min={0} max={60} step={0.5} value={form.experience_years} onChange={(e) => setForm({ ...form, experience_years: e.target.value })} /></label>
            </div>
            <div><span className="label mb-1.5 block">Target role</span><Select value={form.target_role} onChange={(v) => setForm({ ...form, target_role: v })} options={(roles ?? []).map((x) => x.name)} placeholder="Choose a role" /></div>
            <div><span className="label mb-1.5 block">Skills</span><SkillPicker value={skills} onChange={setSkills} /></div>
            {err && <Note tone="warn">{err}</Note>}
            <Button onClick={save}>{saved ? <><Check size={15} /> Saved</> : "Save profile"}</Button>
          </div>
        </Card>
        <Card id="data">
          <CardHeader title={<span className="flex items-center gap-2"><Database size={16} className="text-secondary" /> Data provenance & pipeline</span>} subtitle={r ? `Last run ${r.generated_at} · ${r.runtime_seconds}s` : ""} />
          {!r ? <Skeleton className="m-5 h-72" /> : (
            <div className="space-y-4 p-5 text-[13px]">
              {r.synthetic_postings > 0 ? <Note tone="warn">{fmtInt(r.synthetic_postings)} postings are <b>synthetic demo records</b> (source <code>synthetic-demo-v1</code>), generated to exercise the pipeline. Each is flagged <code>is_synthetic</code> and badged in the UI. Place a real postings CSV in <code>ml/datasets/raw/</code> and re-run <code>python -m ml.pipeline</code> to analyse real data.</Note>
                : <Note>All {fmtInt(r.real_postings)} postings come from real datasets.</Note>}
              <dl className="grid grid-cols-[170px_1fr] gap-x-4 gap-y-2">
                {[["Sources", Object.entries(r.sources).map(([k, v]) => `${k} (${fmtInt(v)})`).join(", ")], ["Date range", r.date_range.join(" → ")],
                  ["Taxonomy", `${r.taxonomy_size} canonical skills; ${r.unique_skills} observed`], ["Job–skill links", fmtInt(r.job_skill_links)],
                  ["Graph", `${r.graph.nodes} nodes · ${r.graph.edges} edges · ${r.graph.prerequisite_links} prerequisite links`],
                  ["NLP", r.nlp], ["Embeddings", r.embedding_backend], ["Trend windows", `${r.windows.previous[0]?.slice(0, 7)}…${r.windows.previous.at(-1)?.slice(0, 7)} vs ${r.windows.recent[0]?.slice(0, 7)}…${r.windows.recent.at(-1)?.slice(0, 7)}`]]
                  .map(([k, v]) => <Fragment key={k}><dt className="text-faint">{k}</dt><dd className="text-[#cbd5e1]">{v}</dd></Fragment>)}
              </dl>
              {r.reference_datasets?.map((d) => (
                <div key={d.dataset} className="rounded-lg border border-good/25 bg-good/[0.04] p-3.5">
                  <div className="flex items-center justify-between"><span className="font-medium text-ink">{d.dataset}</span><span className="text-[11px] text-[#bbf7d0]">real · {d.license}</span></div>
                  <div className="mt-1 text-[12px] text-muted">{fmtInt(d.rows)} occupation–software rows across {fmtInt(d.occupations)} occupations; {fmtInt(d.examples_mapped)} of {fmtInt(d.examples_total)} software examples map onto {d.skills_covered} SkillGraph skills. Used for aliases, per-skill benchmarks and role validation — never in demand or forecast figures.</div>
                  <div className="mt-2 text-[11px] leading-relaxed text-faint">{d.attribution} <a className="text-primary-2 hover:underline" href={d.source_url} target="_blank" rel="noreferrer noopener">Source file</a></div>
                </div>
              ))}
              {meta.keywords?.novel_candidates?.length > 0 && (
                <div className="border-t border-line pt-4">
                  <div className="label mb-2">Taxonomy review queue · rising terms not yet mapped (TF-IDF)</div>
                  <div className="flex flex-wrap gap-1.5">{meta.keywords.novel_candidates.slice(0, 14).map((k) => <span key={k.term} className="rounded-md border border-line px-2 py-0.5 text-[12px] text-muted">{k.term} <span className="num text-faint">{k.previous_df}→{k.recent_df}%</span></span>)}</div>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
