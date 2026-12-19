import { motion } from "framer-motion";
import { Activity, Briefcase, Layers, Rocket, Sparkles } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Donut, DomainRadar, RankBars, SalaryScatter, TrendLines, VolumeBars } from "@/charts/Charts";
import { Card, CardHeader, CardSkeleton, Delta, ErrorState, PageHeader, Segmented, Skeleton, SyntheticBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import type { Overview } from "@/lib/api";
import { fmtInt, fmtPct, windowLabel } from "@/lib/format";

const KPI_ICON: Record<string, any> = { postings: Briefcase, skills: Layers, emerging: Sparkles, fastest: Rocket, avg_skills: Activity };

export default function Dashboard() {
  const { data, error, loading, reload } = useApi<Overview>("/api/dashboard/overview");
  const [mode, setMode] = useState<"rolling" | "share">("rolling");
  const nav = useNavigate();

  if (error) return <ErrorState message={error} onRetry={reload} />;
  return (
    <div>
      <PageHeader eyebrow="Overview" title="Your Job Market Intelligence"
        subtitle="Discover what companies need today and what they may need tomorrow."
        right={data && <div className="text-right text-[12px] text-faint">Recent window <span className="text-muted">{windowLabel(data.windows.recent)}</span><br />vs <span className="text-muted">{windowLabel(data.windows.previous)}</span></div>} />

      {/* KPIs */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        {(data?.kpis ?? Array.from({ length: 5 })).map((k: any, i) => {
          const Icon = k ? KPI_ICON[k.key] : Activity;
          return (
            <motion.div key={k?.key ?? i} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
              <Card className="h-full p-4">
                {k ? (
                  <>
                    <div className="flex items-center justify-between"><span className="text-[12px] text-muted">{k.label}</span><Icon size={15} className="text-faint" /></div>
                    <div className={`num mt-3 truncate font-display font-semibold text-ink ${typeof k.value === "string" ? "text-[17px] leading-[30px]" : "text-[24px]"}`} title={String(k.value)}>
                      {typeof k.value === "number" ? (Number.isInteger(k.value) ? fmtInt(k.value) : k.value) : k.value}
                    </div>
                    <div className="mt-1.5 flex items-center gap-1.5 text-[11.5px]" title={k.change_label}>
                      {k.change != null ? <Delta value={k.change / 100} /> : <span className="text-faint">—</span>}
                      <span className="truncate text-faint">{k.key === "emerging" ? "detected this window" : "vs prior 6 mo"}</span>
                    </div>
                  </>
                ) : <><Skeleton className="h-3 w-24" /><Skeleton className="mt-4 h-7 w-20" /><Skeleton className="mt-3 h-3 w-28" /></>}
              </Card>
            </motion.div>
          );
        })}
      </div>

      {/* A. trends */}
      <div className="mt-5 grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        {loading && !data ? <CardSkeleton h={320} /> : data && (
          <Card>
            <CardHeader title="Skill demand trends" subtitle="Share of postings mentioning each skill, by month"
              right={<Segmented size="sm" value={mode} onChange={setMode} options={[{ value: "rolling", label: "3-mo avg" }, { value: "share", label: "Monthly" }]} />} />
            <div className="px-3 pb-4 pt-3"><TrendLines series={data.demand_trends} mode={mode} /></div>
          </Card>
        )}
        {/* B. top skills */}
        {loading && !data ? <CardSkeleton /> : data && (
          <Card>
            <CardHeader title="Top in-demand skills" subtitle={`Share of postings, ${windowLabel(data.windows.recent)}`}
              right={<Link to="/app/skills" className="text-[12px] text-primary-2 hover:underline">All skills</Link>} />
            <div className="px-3 pb-3 pt-2">
              <RankBars items={data.top_skills.slice(0, 12).map((s) => ({ name: s.name, value: s.recent_share, key: s.slug }))}
                onClickKey={(k) => nav(`/app/skills/${k}`)} />
            </div>
          </Card>
        )}
      </div>

      {/* C/D */}
      <div className="mt-5 grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
        {data ? (
          <Card>
            <CardHeader title="Emerging skills radar" subtitle="Domain average of the top-5 emerging and demand scores (0–100)"
              right={<Link to="/app/emerging" className="text-[12px] text-primary-2 hover:underline">Details</Link>} />
            <div className="px-2 pb-2"><DomainRadar data={data.radar} height={280} /></div>
            <div className="flex justify-center gap-4 pb-4 text-[11.5px] text-muted">
              <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-[#8b5cf6]" />Emerging score</span>
              <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-[#d97706]" />Demand score</span>
            </div>
          </Card>
        ) : <CardSkeleton />}
        {data ? (
          <Card>
            <CardHeader title="Job role distribution" subtitle="Postings by normalised job family" />
            <div className="p-5"><Donut items={data.role_distribution.map((r) => ({ name: r.role, value: r.count }))} height={190} centerLabel="postings" /></div>
          </Card>
        ) : <CardSkeleton />}
        {data ? (
          <Card className="md:col-span-2 2xl:col-span-1">
            <CardHeader title="Fastest emerging" subtitle="Ranked by emerging score" />
            <ul className="divide-y divide-line px-5 pb-3 pt-2">
              {data.emerging.slice(0, 7).map((s) => (
                <li key={s.slug}>
                  <Link to={`/app/skills/${s.slug}`} className="flex items-center justify-between py-2.5 hover:opacity-90">
                    <div className="min-w-0"><div className="truncate text-[13.5px] font-medium">{s.name}</div><div className="text-[11.5px] text-faint">{s.category}</div></div>
                    <div className="flex items-center gap-3"><span className="num text-[12px] text-muted">{fmtPct(s.recent_share)}</span><Delta value={s.growth_rate} /></div>
                  </Link>
                </li>
              ))}
              {data.emerging.length === 0 && <li className="py-6 text-center text-[13px] text-muted">No skill passes the emerging test in this window.</li>}
            </ul>
          </Card>
        ) : <CardSkeleton />}
      </div>

      {/* E/F */}
      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1.4fr]">
        {data ? (
          <Card>
            <CardHeader title="Skill category distribution" subtitle="Skill mentions by category, all postings" />
            <div className="px-3 pb-3 pt-2">
              <RankBars labelWidth={158} items={data.category_distribution.map((c) => ({ name: c.category, value: c.mentions }))}
                valueLabel={(v) => fmtInt(v)} color="#0891b2" />
            </div>
          </Card>
        ) : <CardSkeleton />}
        {data ? (
          <Card>
            <CardHeader title="Salary association vs demand" subtitle="Each dot is a skill with ≥60 salaried postings. Y: salary difference holding role, seniority and country fixed." />
            <div className="px-2 pb-3 pt-2"><SalaryScatter data={data.salary_vs_demand} /></div>
          </Card>
        ) : <CardSkeleton />}
      </div>

      {data && (
        <Card className="mt-5">
          <CardHeader title="Posting volume" subtitle={`Monthly postings analysed · ${data.provenance.date_range?.join(" → ")}`}
            right={data.provenance.synthetic ? <SyntheticBadge /> : null} />
          <div className="px-4 pb-4 pt-2"><VolumeBars data={data.monthly_volume} /></div>
        </Card>
      )}
    </div>
  );
}
