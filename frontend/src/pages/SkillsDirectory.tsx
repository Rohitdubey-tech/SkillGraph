import { motion } from "framer-motion";
import { ArrowUpDown, Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Sparkline } from "@/charts/Charts";
import { Card, Delta, EmptyState, ErrorState, PageHeader, Segmented, Select, Skeleton, TrendBadge } from "@/components/ui";
import { useApi, useDebounced } from "@/hooks/useApi";
import { qs, type Page, type SkillCard } from "@/lib/api";
import { fmtGrowth, fmtInt, fmtPct } from "@/lib/format";
import { CATEGORY_COLORS } from "@/lib/palette";

export default function SkillsDirectory() {
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [trend, setTrend] = useState("");
  const [sort, setSort] = useState("demand");
  const [view, setView] = useState<"table" | "grid">("table");
  const dq = useDebounced(q);
  const { data: cats } = useApi<{ name: string; skills: number }[]>("/api/skills/categories");
  const { data, error, loading, reload } = useApi<Page<SkillCard>>(`/api/skills${qs({ q: dq, category, trend, sort, page_size: 200 })}`);

  return (
    <div>
      <PageHeader eyebrow="Skills intelligence" title="Skill Demand Analytics"
        subtitle="Every canonical skill extracted from postings — how often it is requested, how that is changing, and how it relates to salary." />
      <Card className="mb-5 flex flex-wrap items-center gap-2.5 p-3">
        <div className="relative min-w-[220px] flex-1"><Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <input className="input pl-9" placeholder="Search skills…" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <Select className="w-52" value={category} onChange={setCategory} options={(cats ?? []).map((c) => ({ value: c.name, label: `${c.name} (${c.skills})` }))} placeholder="All categories" />
        <Select className="w-40" value={trend} onChange={setTrend} options={["Emerging", "Growing", "Core", "Stable", "Declining"]} placeholder="Any trend" />
        <Select className="w-44" value={sort} onChange={setSort} options={[{ value: "demand", label: "Sort: demand" }, { value: "growth", label: "Sort: growth" }, { value: "emerging", label: "Sort: emerging score" }, { value: "salary", label: "Sort: salary assoc." }, { value: "name", label: "Sort: A–Z" }]} />
        <Segmented size="sm" value={view} onChange={setView} options={[{ value: "table", label: "Table" }, { value: "grid", label: "Cards" }]} />
      </Card>
      {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <Skeleton className="h-[520px]" /> : !data?.items.length ? (
        <Card><EmptyState title="No skills found" body="Try a different search or clear the filters." /></Card>
      ) : view === "table" ? (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[860px] text-[13px]">
            <thead><tr className="border-b border-line text-left text-[11.5px] uppercase tracking-wide text-faint">
              <th className="px-5 py-3 font-medium">Skill</th><th className="px-3 py-3 font-medium">Category</th>
              <th className="px-3 py-3 text-right font-medium">Mentions</th><th className="px-3 py-3 text-right font-medium">Share (recent)</th>
              <th className="px-3 py-3 text-right font-medium"><span className="inline-flex items-center gap-1">Growth <ArrowUpDown size={11} /></span></th>
              <th className="px-3 py-3 font-medium">History</th><th className="px-3 py-3 font-medium">Trend</th><th className="px-5 py-3 text-right font-medium">Salary assoc.</th></tr></thead>
            <tbody className="divide-y divide-line">
              {data.items.map((s) => (
                <tr key={s.slug} className="transition-colors hover:bg-white/[0.02]">
                  <td className="px-5 py-2.5"><Link to={`/app/skills/${s.slug}`} className="font-medium text-ink hover:text-primary-2">{s.name}</Link></td>
                  <td className="px-3 py-2.5"><span className="inline-flex items-center gap-1.5 text-muted"><span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_COLORS[s.category] }} />{s.category}</span></td>
                  <td className="num px-3 py-2.5 text-right text-muted">{fmtInt(s.total_mentions)}</td>
                  <td className="num px-3 py-2.5 text-right text-ink">{fmtPct(s.recent_share)}</td>
                  <td className="px-3 py-2.5 text-right"><Delta value={s.growth_rate} /></td>
                  <td className="px-3 py-1.5"><Sparkline values={s.sparkline} color={CATEGORY_COLORS[s.category]} /></td>
                  <td className="px-3 py-2.5"><TrendBadge label={s.trend_label} /></td>
                  <td className="num px-5 py-2.5 text-right text-muted">{s.salary_premium == null ? "—" : fmtGrowth(s.salary_premium, 1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {data.items.map((s, i) => (
            <motion.div key={s.slug} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i * 0.015, 0.4) }}>
              <Link to={`/app/skills/${s.slug}`} className="card card-hover block p-4">
                <div className="flex items-start justify-between"><div><div className="font-medium">{s.name}</div><div className="text-[11.5px] text-faint">{s.category}</div></div><TrendBadge label={s.trend_label} /></div>
                <div className="mt-4 flex items-end justify-between">
                  <div><div className="num font-display text-[22px] font-semibold">{fmtPct(s.recent_share)}</div><Delta value={s.growth_rate} className="text-[12px]" /></div>
                  <Sparkline values={s.sparkline} color={CATEGORY_COLORS[s.category]} w={110} h={36} />
                </div>
              </Link>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}
