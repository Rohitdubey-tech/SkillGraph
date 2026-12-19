import { AnimatePresence, motion } from "framer-motion";
import { BookmarkPlus, BrainCircuit, ChevronDown, FlaskConical, Hammer, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import SkillPicker from "@/components/SkillPicker";
import { Button, Card, Delta, Meter, Note, PageHeader, Select, SkillChip, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useAuth } from "@/hooks/useAuth";
import { api, type RecResult, type Recommendation, type Role } from "@/lib/api";
import { fmtGrowth, fmtPct } from "@/lib/format";

const PRIORITY = { High: "#f0abfc", Medium: "#a5b4fc", Low: "#94a3b8" } as const;

function RecCard({ r, i }: { r: Recommendation; i: number }) {
  const [open, setOpen] = useState(i < 2);
  const e = r.evidence;
  return (
    <motion.div layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }} className="card overflow-hidden">
      <button onClick={() => setOpen(!open)} className="flex w-full items-start gap-4 p-5 text-left" aria-expanded={open}>
        <div className="num grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-primary/15 text-[13px] font-semibold text-primary-2">{i + 1}</div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[15px] font-semibold">{r.title}</span>
            <span className="rounded-md border px-1.5 text-[11px] font-medium" style={{ color: PRIORITY[r.priority], borderColor: `${PRIORITY[r.priority]}40` }}>{r.priority} priority</span>
            <span className="text-[11.5px] text-faint">{r.category}</span>
          </div>
          <p className="mt-1.5 text-[13px] leading-relaxed text-muted">{r.reason}</p>
        </div>
        <ChevronDown size={16} className={`mt-1 shrink-0 text-faint transition ${open ? "rotate-180" : ""}`} />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div initial={{ height: 0 }} animate={{ height: "auto" }} exit={{ height: 0 }} className="overflow-hidden">
            <div className="grid gap-5 border-t border-line px-5 py-4 md:grid-cols-3">
              <div>
                <div className="label mb-2">Market evidence</div>
                <dl className="space-y-1.5 text-[12.5px]">
                  <div className="flex justify-between"><dt className="text-faint">In role postings</dt><dd className="num">{fmtPct(e.role_prevalence, 0)}</dd></div>
                  <div className="flex justify-between"><dt className="text-faint">Listed as required</dt><dd className="num">{e.required_ratio != null ? fmtPct(e.required_ratio * 100, 0) : "—"}</dd></div>
                  <div className="flex justify-between"><dt className="text-faint">All-market share</dt><dd className="num">{fmtPct(e.market_share)}</dd></div>
                  <div className="flex justify-between"><dt className="text-faint">Growth ({e.window})</dt><dd><Delta value={e.growth_rate} /></dd></div>
                  {e.salary_premium != null && <div className="flex justify-between"><dt className="text-faint">Salary association</dt><dd className="num">{fmtGrowth(e.salary_premium, 1)}</dd></div>}
                </dl>
              </div>
              <div>
                <div className="label mb-2">Related job roles</div>
                <div className="space-y-1.5">{r.related_roles.length ? r.related_roles.map((x) => (
                  <div key={x.role}><div className="flex justify-between text-[12.5px]"><span>{x.role}</span><span className="num text-faint">{x.prevalence.toFixed(0)}%</span></div><Meter value={x.prevalence} className="mt-1" /></div>)) : <span className="text-[12.5px] text-faint">Mostly specific to this role</span>}</div>
              </div>
              <div>
                <div className="label mb-2">Learning sequence</div>
                <div className="flex flex-wrap items-center gap-1.5">{r.learning_sequence.map((s, j) => (
                  <span key={s} className="flex items-center gap-1.5">{j > 0 && <span className="text-faint">→</span>}<SkillChip name={s} slug={encodeURIComponent(s)} tone={s === r.skill ? "required" : "default"} /></span>))}</div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default function Assistant() {
  const { profile, user, saveProfile } = useAuth();
  const { data: roles } = useApi<Role[]>("/api/career/roles");
  const [skills, setSkills] = useState<string[]>(profile?.skills?.length ? profile.skills : ["Python", "SQL", "Pandas", "Excel"]);
  const [role, setRole] = useState(profile?.target_role ?? "Data Scientist");
  const [res, setRes] = useState<RecResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setBusy(true); setSaved(false);
    const t = setTimeout(() => api<RecResult>("/api/recommendations/generate", { method: "POST", json: { skills, target_role: role } })
      .then(setRes).finally(() => setBusy(false)), 250);
    return () => clearTimeout(t);
  }, [skills, role]);

  const save = async () => {
    await saveProfile({ skills, target_role: role });
    await api("/api/recommendations/generate", { method: "POST", json: { skills, target_role: role, save: true } });
    setSaved(true);
  };

  return (
    <div>
      <PageHeader eyebrow="AI assistant" title="AI Career Recommendations"
        subtitle="Personalised next steps grounded in your actual skill gaps and measured market demand — every recommendation shows its evidence." />
      <div className="grid gap-5 xl:grid-cols-[360px_1fr]">
        <div className="space-y-5">
          <Card className="p-5">
            <div className="flex items-center gap-2 text-[15px] font-semibold"><BrainCircuit size={17} className="text-primary-2" /> Your profile</div>
            <div className="label mb-1.5 mt-5">Skills you have</div>
            <SkillPicker value={skills} onChange={setSkills} />
            {res?.unrecognized_skills.length ? <p className="mt-2 text-[11.5px] text-faint">Not in taxonomy (ignored): {res.unrecognized_skills.join(", ")}</p> : null}
            <div className="label mb-1.5 mt-5">Target role</div>
            <Select value={role} onChange={setRole} options={(roles ?? []).map((r) => r.name)} />
            {user && <Button variant="outline" className="mt-5 w-full" onClick={save} disabled={saved}><BookmarkPlus size={15} /> {saved ? "Saved to your workspace" : "Save profile & plan"}</Button>}
          </Card>
          {res && (
            <Card className="p-5">
              <div className="label">Market coverage for {res.role}</div>
              <div className="num mt-1 font-display text-[34px] font-semibold">{fmtPct(res.coverage, 0)}</div>
              <Meter value={res.coverage} className="mt-2" />
              <p className="mt-2 text-[12px] leading-relaxed text-faint">Share of this role's skill demand (weighted by how often each skill appears) that your profile covers.</p>
              {res.matched.length > 0 && <div className="mt-4 flex flex-wrap gap-1.5">{res.matched.map((s) => <SkillChip key={s} name={s} tone="have" />)}</div>}
            </Card>
          )}
        </div>
        <div className="space-y-4">
          {busy && !res && Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-28" />)}
          {res && (
            <>
              <div className="flex items-center justify-between"><div className="text-[15px] font-semibold">Recommended next skills</div>{busy && <Loader2 size={15} className="animate-spin text-faint" />}</div>
              {res.recommendations.map((r, i) => <RecCard key={r.skill} r={r} i={i} />)}
              {res.recommendations.length === 0 && <Card className="p-8 text-center text-muted">You already cover this role's frequently requested skills. Explore <Link className="text-primary-2" to="/app/emerging">emerging skills</Link> to differentiate.</Card>}
              {res.projects.length > 0 && (
                <Card className="p-5">
                  <div className="mb-3 flex items-center gap-2 text-[15px] font-semibold"><Hammer size={16} className="text-secondary" /> Projects that prove the combination</div>
                  <div className="space-y-3">{res.projects.map((p) => (
                    <div key={p.title} className="rounded-lg border border-line p-4"><div className="font-medium">{p.title}</div><p className="mt-1 text-[12.5px] leading-relaxed text-muted">{p.reason}</p>
                      <div className="mt-2 flex flex-wrap gap-1.5">{p.skills.map((s) => <SkillChip key={s} name={s} />)}</div></div>))}</div>
                </Card>
              )}
              <Note><FlaskConical size={13} className="mr-1 inline" />{res.method}. {res.disclaimer}</Note>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
