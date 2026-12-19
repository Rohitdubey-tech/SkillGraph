import { motion } from "framer-motion";
import { Info } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";
import { TooltipBox } from "@/charts/ChartTooltip";
import { Sparkline } from "@/charts/Charts";
import { Card, CardHeader, Delta, ErrorState, PageHeader, Segmented, Skeleton, TrendBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import type { TrendRow, Windows } from "@/lib/api";
import { fmtPct, windowLabel } from "@/lib/format";
import { CATEGORY_COLORS, SERIES } from "@/lib/palette";

interface Trending {
  windows: Windows; method: Record<string, string>; counts: Record<string, number>;
  emerging: TrendRow[]; growing: TrendRow[]; declining: TrendRow[]; core: TrendRow[];
}
const DOMAINS = ["AI & Machine Learning", "Cloud Computing", "Data Engineering", "Cybersecurity", "Software Development", "Business Intelligence"];

export default function Emerging() {
  const { data, error, reload } = useApi<Trending>("/api/skills/trending?limit=40");
  const [tab, setTab] = useState<"emerging" | "growing" | "declining" | "core">("emerging");

  const radar = useMemo(() => {
    if (!data) return [];
    const all = [...data.emerging, ...data.growing, ...data.core, ...data.declining];
    return DOMAINS.map((d) => {
      const rows = all.filter((s) => s.domain === d);
      const top = [...rows].sort((a, b) => b.emerging_score - a.emerging_score).slice(0, 4);
      return { domain: ({ "AI & Machine Learning": "AI & ML", "Cloud Computing": "Cloud", "Data Engineering": "Data Eng.", Cybersecurity: "Security", "Software Development": "Software", "Business Intelligence": "BI" } as Record<string, string>)[d] ?? d, full: d,
        momentum: top.length ? top.reduce((s, x) => s + x.emerging_score, 0) / top.length : 0,
        growth: rows.length ? Math.max(0, (100 * rows.reduce((s, x) => s + (x.growth_rate ?? 0) * x.recent_share, 0)) / (rows.reduce((s, x) => s + x.recent_share, 0) || 1)) : 0,
        leaders: top.slice(0, 3).map((x) => x.name) };
    });
  }, [data]);

  if (error) return <ErrorState message={error} onRetry={reload} />;
  const rows = data ? data[tab] : [];
  return (
    <div>
      <PageHeader eyebrow="Emerging skills" title="Emerging Skills Radar"
        subtitle="Skills whose share of postings is rising significantly from a low base. Popularity alone never makes a skill “emerging”."
        right={data && <div className="text-right text-[12px] text-faint">Recent <span className="text-muted">{windowLabel(data.windows.recent)}</span><br />vs previous <span className="text-muted">{windowLabel(data.windows.previous)}</span></div>} />

      <div className="grid gap-5 lg:grid-cols-[1fr_1.15fr]">
        <Card>
          <CardHeader title="Momentum by domain" subtitle="Average emerging score of each domain's top-4 skills, and share-weighted growth (%)" />
          {data ? (
            <ResponsiveContainer width="100%" height={340}>
              <RadarChart data={radar} outerRadius="70%">
                <PolarGrid />
                <PolarAngleAxis dataKey="domain" tick={{ fill: "#cbd5e1", fontSize: 11.5 }} />
                <PolarRadiusAxis tick={false} axisLine={false} domain={[0, 100]} />
                <Radar name="Emerging score" dataKey="momentum" stroke={SERIES[0]} fill={SERIES[0]} fillOpacity={0.25} strokeWidth={2} animationDuration={900} />
                <Radar name="Growth %" dataKey="growth" stroke={SERIES[2]} fill={SERIES[2]} fillOpacity={0.08} strokeWidth={2} animationDuration={900} />
                <Tooltip content={({ active, payload }) => active && payload?.length ? (
                  <TooltipBox title={payload[0].payload.full} rows={payload.map((p) => ({ color: String(p.color), label: p.name, value: Number(p.value).toFixed(0) }))}
                    footer={`Leaders: ${payload[0].payload.leaders.join(", ") || "—"}`} />) : null} />
              </RadarChart>
            </ResponsiveContainer>
          ) : <Skeleton className="m-5 h-[300px]" />}
          <div className="flex justify-center gap-4 pb-4 text-[11.5px] text-muted">
            <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm" style={{ background: SERIES[0] }} />Emerging score</span>
            <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm" style={{ background: SERIES[2] }} />Growth %</span>
          </div>
        </Card>
        <Card className="p-5">
          <div className="mb-3 flex items-center gap-2 text-[15px] font-semibold"><Info size={16} className="text-secondary" /> How a skill is classified</div>
          {data ? (
            <dl className="space-y-3 text-[13px]">
              {[["Growth", data.method.growth], ["Trend test", data.method.trend], ["Emerging", data.method.emerging], ["Growing", data.method.growing], ["Declining", data.method.declining], ["Support", data.method.min_support]].map(([k, v]) => (
                <div key={k} className="grid grid-cols-[90px_1fr] gap-3"><dt className="text-faint">{k}</dt><dd className="leading-relaxed text-[#cbd5e1]">{v}</dd></div>
              ))}
            </dl>
          ) : <Skeleton className="h-60" />}
          {data && (
            <div className="mt-5 flex flex-wrap gap-2 border-t border-line pt-4">
              {Object.entries(data.counts).map(([k, v]) => <span key={k} className="inline-flex items-center gap-1.5"><TrendBadge label={k} /><span className="num text-[12px] text-muted">{v}</span></span>)}
            </div>
          )}
        </Card>
      </div>

      <Card className="mt-5">
        <div className="flex flex-wrap items-center justify-between gap-3 px-5 pt-5">
          <div><div className="text-[15px] font-semibold">Skill trajectories</div><div className="text-[12.5px] text-muted">Current demand, growth, category and the 3-month rolling trend</div></div>
          <Segmented value={tab} onChange={setTab} options={[{ value: "emerging", label: `Emerging ${data ? `· ${data.emerging.length}` : ""}` }, { value: "growing", label: "Growing" }, { value: "declining", label: "Declining" }, { value: "core", label: "Core" }]} />
        </div>
        <div className="overflow-x-auto p-2">
          <table className="w-full min-w-[820px] text-[13px]">
            <thead><tr className="text-left text-[11.5px] uppercase tracking-wide text-faint">
              <th className="px-3 py-3 font-medium">Skill</th><th className="px-3 py-3 text-right font-medium">Current demand</th><th className="px-3 py-3 text-right font-medium">Growth</th>
              <th className="px-3 py-3 text-right font-medium">YoY</th><th className="px-3 py-3 font-medium">Category</th><th className="px-3 py-3 text-right font-medium">Roles (prev → now)</th>
              <th className="px-3 py-3 font-medium">Trend</th><th className="px-3 py-3 text-right font-medium">Score</th></tr></thead>
            <tbody className="divide-y divide-line">
              {!data && Array.from({ length: 6 }).map((_, i) => <tr key={i}><td colSpan={8} className="px-3 py-2"><Skeleton className="h-8" /></td></tr>)}
              {rows.map((s, i) => (
                <motion.tr key={s.slug} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: i * 0.02 }} className="hover:bg-white/[0.02]">
                  <td className="px-3 py-2.5"><Link to={`/app/skills/${s.slug}`} className="font-medium hover:text-primary-2">{s.name}</Link>
                    {s.trend_pvalue != null && <div className="num text-[11px] text-faint">p {s.trend_pvalue < 0.001 ? "< 0.001" : `= ${s.trend_pvalue.toFixed(3)}`} · {s.recent_mentions} mentions</div>}</td>
                  <td className="num px-3 py-2.5 text-right">{fmtPct(s.recent_share)}<div className="text-[11px] text-faint">from {fmtPct(s.previous_share)}</div></td>
                  <td className="px-3 py-2.5 text-right"><Delta value={s.growth_rate} /></td>
                  <td className="px-3 py-2.5 text-right"><Delta value={s.yoy_growth} /></td>
                  <td className="px-3 py-2.5"><span className="inline-flex items-center gap-1.5 text-muted"><span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_COLORS[s.category] }} />{s.category}</span></td>
                  <td className="num px-3 py-2.5 text-right text-muted">{s.role_breadth_prev} → {s.role_breadth}</td>
                  <td className="px-3 py-1.5"><Sparkline values={s.sparkline} color={tab === "declining" ? "#e5484d" : CATEGORY_COLORS[s.category]} /></td>
                  <td className="num px-3 py-2.5 text-right font-medium">{s.emerging_score.toFixed(0)}</td>
                </motion.tr>
              ))}
              {data && rows.length === 0 && <tr><td colSpan={8} className="py-10 text-center text-muted">No skills in this group for the current window.</td></tr>}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
