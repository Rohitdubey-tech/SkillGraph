import { motion } from "framer-motion";
import { Check, CircleDashed, GitMerge } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClusterMap } from "@/charts/Charts";
import SkillPicker from "@/components/SkillPicker";
import { Card, CardHeader, Delta, ErrorState, Meter, PageHeader, Skeleton, Stat } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useAuth } from "@/hooks/useAuth";
import { api, type Role, type RoleSkill } from "@/lib/api";
import { fmtInt, fmtMoney, fmtPct } from "@/lib/format";

interface PathRes {
  role: string; description: string; posting_count: number; median_salary_usd: number | null; growth_rate: number | null; coverage: number;
  required: RoleSkill[]; optional: RoleSkill[]; related_roles: { role: string; similarity: number }[]; method: string; unrecognized_skills: string[];
  onet_reference: { occupations: { soc: string; title: string }[]; tools_in_profile: number; alignment: number | null; note: string;
    confirmed: { skill: string; tier: string; hot: boolean; in_demand: boolean }[]; market_only: string[]; onet_only: string[] } | null;
  learning_path: { step: number; skill: string; stage: string; depends_on: string[]; prevalence: number; have: boolean; trend_label: string | null; growth_rate: number | null; recent_share: number | null; description: string | null }[];
}
interface Clusters { k: number; silhouette: number; ari_vs_roles: number; purity: number; clusters: { cluster_id: number; size: number; label: string; dominant_role: string; dominant_share: number; top_skills: { skill: string; prevalence: number; lift: number }[] }[]; points: { x: number; y: number; cluster: number; role: string }[] }

const STAGE_COLOR: Record<string, string> = { Foundation: "#22d3ee", Core: "#8b5cf6", Advanced: "#db2777", Specialization: "#d97706" };

export default function Careers() {
  const { profile } = useAuth();
  const { data: roles, error } = useApi<Role[]>("/api/career/roles");
  const { data: clusters } = useApi<Clusters>("/api/career/clusters");
  const [role, setRole] = useState(profile?.target_role ?? "Data Scientist");
  const [skills, setSkills] = useState<string[]>(profile?.skills ?? []);
  const [res, setRes] = useState<PathRes | null>(null);
  const [cl, setCl] = useState<number | null>(null);

  useEffect(() => {
    api<PathRes>("/api/career/learning-path", { method: "POST", json: { target_role: role, current_skills: skills } }).then(setRes).catch(() => setRes(null));
  }, [role, skills]);

  if (error) return <ErrorState message={error} />;
  return (
    <div>
      <PageHeader eyebrow="Career intelligence" title="Career Path Intelligence"
        subtitle="Pick a target role. Required and optional skills come from how often each skill appears in that role's postings; the sequence follows prerequisite links measured in the data." />
      <div className="mb-5 flex gap-2 overflow-x-auto pb-1">
        {(roles ?? []).map((r) => (
          <button key={r.slug} onClick={() => setRole(r.name)}
            className={`shrink-0 rounded-xl border px-4 py-3 text-left transition ${role === r.name ? "border-primary/60 bg-primary/10" : "border-line bg-card hover:border-line-2"}`}>
            <div className="text-[13.5px] font-medium">{r.name}</div>
            <div className="num mt-0.5 flex items-center gap-2 text-[11.5px] text-faint">{fmtInt(r.posting_count)} postings <Delta value={r.growth_rate} className="text-[11px]" /></div>
          </button>
        ))}
        {!roles && Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-16 w-40 shrink-0" />)}
      </div>

      <Card className="mb-5 p-4"><div className="label mb-2">Your current skills (optional — marks what you already have)</div><SkillPicker value={skills} onChange={setSkills} /></Card>

      {res ? (
        <>
          <Card className="grid grid-cols-2 gap-6 p-5 md:grid-cols-5">
            <div className="col-span-2"><div className="text-[18px] font-semibold">{res.role}</div><p className="mt-1 text-[12.5px] leading-relaxed text-muted">{res.description}</p></div>
            <Stat label="Postings" value={fmtInt(res.posting_count)} sub={<Delta value={res.growth_rate} className="text-[12px]" />} />
            <Stat label="Median salary" value={fmtMoney(res.median_salary_usd)} sub="USD-equivalent, where listed" />
            <div><div className="label">Your coverage</div><div className="num mt-1 text-[20px] font-semibold">{fmtPct(res.coverage, 0)}</div><Meter value={res.coverage} className="mt-2" /></div>
          </Card>

          <div className="mt-5 grid gap-5 xl:grid-cols-[1.5fr_1fr]">
            <Card>
              <CardHeader title="Structured learning path" subtitle={res.method} />
              <ol className="relative px-5 pb-5 pt-4">
                <div className="absolute bottom-8 left-[33px] top-8 w-px bg-line" />
                {res.learning_path.map((s, i) => (
                  <motion.li key={s.skill} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }} className="relative flex gap-4 py-2">
                    <div className={`num relative z-10 grid h-7 w-7 shrink-0 place-items-center rounded-full border text-[11.5px] font-semibold ${s.have ? "border-good/50 bg-good/15 text-[#bbf7d0]" : "border-line-2 bg-card text-muted"}`}>
                      {s.have ? <Check size={13} /> : s.step}
                    </div>
                    <div className="min-w-0 flex-1 rounded-lg border border-line px-3.5 py-2.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link to={`/app/skills/${encodeURIComponent(s.skill)}`} className="font-medium hover:text-primary-2">{s.skill}</Link>
                        <span className="rounded px-1.5 text-[10.5px] font-medium" style={{ color: STAGE_COLOR[s.stage], background: `${STAGE_COLOR[s.stage]}1f` }}>{s.stage}</span>
                        {s.have && <span className="text-[11px] text-[#bbf7d0]">you have this</span>}
                        <span className="num ml-auto text-[11.5px] text-faint">in {fmtPct(s.prevalence, 0)} of postings</span>
                      </div>
                      {s.depends_on.length > 0 && <div className="mt-1 flex items-center gap-1 text-[11.5px] text-faint"><GitMerge size={12} /> after {s.depends_on.join(", ")}</div>}
                    </div>
                  </motion.li>
                ))}
              </ol>
            </Card>
            <div className="space-y-5">
              {(["required", "optional"] as const).map((t) => (
                <Card key={t}>
                  <CardHeader title={t === "required" ? "Required skills" : "Optional skills"} subtitle={t === "required" ? "In ≥40% of this role's postings" : "In 12–40% of postings"} />
                  <ul className="space-y-2 px-5 pb-4 pt-3">
                    {res[t].slice(0, 12).map((s) => (
                      <li key={s.skill} className="text-[12.5px]">
                        <div className="flex items-center justify-between"><span className="flex items-center gap-1.5">{s.have ? <Check size={13} className="text-good" /> : <CircleDashed size={13} className="text-faint" />}{s.skill}</span><span className="num text-faint">{s.prevalence.toFixed(0)}%</span></div>
                        <Meter value={s.prevalence} className="mt-1" color={s.have ? "#22c55e" : t === "required" ? "#8b5cf6" : "#0891b2"} />
                      </li>
                    ))}
                  </ul>
                </Card>
              ))}
              {res.onet_reference && (
                <Card className="p-5">
                  <div className="flex items-start justify-between gap-3"><div className="text-[15px] font-semibold">O*NET alignment</div>
                    <span className="rounded-full border border-good/30 bg-good/[0.07] px-2 py-0.5 text-[10.5px] font-medium text-[#bbf7d0]">Real reference data</span></div>
                  <div className="mt-1 text-[12px] text-muted">vs {res.onet_reference.occupations.map((o) => `${o.title} (${o.soc})`).join(", ")}</div>
                  {res.onet_reference.alignment != null && (
                    <div className="mt-3"><div className="flex justify-between text-[12.5px]"><span className="text-muted">Tools in this profile that O*NET also lists</span><span className="num">{fmtPct(res.onet_reference.alignment * 100, 0)}</span></div>
                      <Meter value={res.onet_reference.alignment * 100} className="mt-1" color="#22c55e" /></div>)}
                  <div className="label mt-4 mb-1.5">Confirmed by O*NET</div>
                  <div className="flex flex-wrap gap-1">{res.onet_reference.confirmed.map((c) => <span key={c.skill} className="rounded-md border border-good/25 bg-good/[0.06] px-1.5 py-0.5 text-[11.5px] text-[#bbf7d0]">{c.skill}{c.hot ? " · hot" : ""}</span>)}</div>
                  {res.onet_reference.market_only.length > 0 && <><div className="label mt-3 mb-1.5">In postings, not in O*NET's list</div><div className="text-[12px] text-muted">{res.onet_reference.market_only.join(", ")}</div></>}
                  {res.onet_reference.onet_only.length > 0 && <><div className="label mt-3 mb-1.5">O*NET lists, rare in postings</div><div className="text-[12px] text-muted">{res.onet_reference.onet_only.slice(0, 10).join(", ")}</div></>}
                  <p className="mt-3 text-[11px] leading-relaxed text-faint">{res.onet_reference.note} Source: O*NET 31.1, USDOL/ETA, CC BY 4.0; modified by SkillGraph.</p>
                </Card>
              )}
              <Card className="p-5">
                <div className="text-[15px] font-semibold">Related roles</div>
                <div className="mt-3 space-y-2">{res.related_roles.map((r) => (
                  <button key={r.role} onClick={() => setRole(r.role)} className="flex w-full items-center justify-between text-[13px] hover:text-primary-2"><span>{r.role}</span><span className="num text-faint">{(r.similarity * 100).toFixed(0)}% skill overlap</span></button>))}</div>
              </Card>
            </div>
          </div>
        </>
      ) : <Skeleton className="h-96" />}

      <Card className="mt-5">
        <CardHeader title="Discovered job families (K-Means on skill combinations)"
          subtitle={clusters ? `k = ${clusters.k} chosen by silhouette (${clusters.silhouette.toFixed(3)}). Agreement with posted roles: ARI ${clusters.ari_vs_roles.toFixed(2)}, purity ${(clusters.purity * 100).toFixed(0)}%. Select a family to highlight it.` : ""} />
        {clusters ? (
          <div className="grid gap-4 p-5 lg:grid-cols-[1.2fr_1fr]">
            <div className="rounded-lg border border-line bg-[#0a0f1c]"><ClusterMap points={clusters.points} selected={cl} /></div>
            <div className="grid max-h-[360px] gap-2 overflow-y-auto pr-1">
              {clusters.clusters.map((c) => (
                <button key={c.cluster_id} onMouseEnter={() => setCl(c.cluster_id)} onFocus={() => setCl(c.cluster_id)} onClick={() => setCl(cl === c.cluster_id ? null : c.cluster_id)}
                  className={`rounded-lg border p-3 text-left transition ${cl === c.cluster_id ? "border-primary/50 bg-primary/[0.07]" : "border-line hover:border-line-2"}`}>
                  <div className="flex items-center justify-between"><span className="text-[13px] font-medium">#{c.cluster_id + 1} · {c.label}</span><span className="num text-[11.5px] text-faint">{fmtInt(c.size)}</span></div>
                  <div className="mt-1 text-[11.5px] text-muted">{c.top_skills.slice(0, 5).map((s) => s.skill).join(" · ")}</div>
                </button>
              ))}
            </div>
          </div>
        ) : <Skeleton className="m-5 h-[340px]" />}
      </Card>
    </div>
  );
}
