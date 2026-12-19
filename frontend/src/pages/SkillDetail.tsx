import { ArrowLeft, ArrowRight, Network } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { ForecastChart, RankBars } from "@/charts/Charts";
import { Badge, Card, CardHeader, Delta, ErrorState, Meter, Note, PageHeader, SkillChip, Skeleton, Stat, SyntheticBadge, TrendBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import type { FcPoint, HistPoint, SkillCard } from "@/lib/api";
import { fmtDate, fmtGrowth, fmtInt, fmtMoney, fmtPct, windowLabel } from "@/lib/format";
import { CATEGORY_COLORS } from "@/lib/palette";

interface Detail extends SkillCard {
  aliases: string[]; required_mentions: number; yoy_growth: number | null; trend_pvalue: number | null; pagerank: number; degree: number;
  onet_title: string | null; esco_label: string | null;
  salary: { premium: number; low: number; high: number; median_with_skill: number; n: number; note: string } | null;
  stats: { roles?: { role: string; prevalence: number; count: number }[]; industries?: { industry: string; count: number; share: number }[];
    levels?: Record<string, number>; required_ratio?: number; windows?: { recent: string[]; previous: string[] }; previous_share?: number;
    monthly_growth_pct?: number; role_breadth?: number; role_breadth_prev?: number };
  history: HistPoint[]; forecast: FcPoint[];
  related: { name: string; slug: string; category: string; count: number; npmi: number; lift: number; p_other_given_this: number; p_this_given_other: number; trend: string }[];
  explanation: { top: { feature: string; contribution: number; value: number }[] } | null;
  learning_sequence: { before: string[]; skill: string; after: string[] };
  recent_jobs: { id: number; title: string; company: string; location: string; posted_date: string; is_synthetic: boolean }[];
  onet: { examples: string[]; occupations: number; hot_share: number; in_demand_occupations: number; top_occupations: string[]; attribution: string } | null;
}

export default function SkillDetail() {
  const { slug } = useParams();
  const { data: d, error, reload } = useApi<Detail>(`/api/skills/${slug}`);
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!d) return <div className="space-y-4"><Skeleton className="h-10 w-72" /><Skeleton className="h-28" /><Skeleton className="h-80" /></div>;
  const color = CATEGORY_COLORS[d.category] ?? "#8b5cf6";
  const w = d.stats.windows;
  return (
    <div>
      <Link to="/app/skills" className="mb-4 inline-flex items-center gap-1.5 text-[12.5px] text-muted hover:text-ink"><ArrowLeft size={14} /> All skills</Link>
      <PageHeader eyebrow={d.category} title={d.name} subtitle={d.description}
        right={<div className="flex items-center gap-2"><TrendBadge label={d.trend_label} /><Link to={`/app/network?focus=${d.slug}`} className="inline-flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-[12.5px] text-muted hover:border-primary/40 hover:text-ink"><Network size={14} /> View in graph</Link></div>} />

      <Card className="grid grid-cols-2 gap-6 p-5 md:grid-cols-3 xl:grid-cols-6">
        <Stat label="Total mentions" value={fmtInt(d.total_mentions)} sub={`${fmtPct(100 * (d.stats.required_ratio ?? 0), 0)} as required`} />
        <Stat label="Share of postings" value={fmtPct(d.posting_share)} sub="all time" />
        <Stat label="Recent share" value={fmtPct(d.recent_share)} sub={windowLabel(w?.recent)} />
        <Stat label="Growth" value={<Delta value={d.growth_rate} className="text-[20px]" />} sub={`vs ${windowLabel(w?.previous)}`} />
        <Stat label="Year over year" value={<Delta value={d.yoy_growth} className="text-[20px]" />} sub={d.trend_pvalue != null ? `trend p = ${d.trend_pvalue < 0.001 ? "<0.001" : d.trend_pvalue.toFixed(3)}` : undefined} />
        <Stat label="Salary association" value={d.salary ? fmtGrowth(d.salary.premium, 1) : "—"} sub={d.salary ? `95% CI ${fmtGrowth(d.salary.low, 1)} to ${fmtGrowth(d.salary.high, 1)}` : "insufficient salary data"} />
      </Card>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        <Card>
          <CardHeader title="Historical demand & forecast" subtitle="3-month rolling share (solid), monthly share (faint), 12-month forecast with 80% interval (dashed + band)" />
          <div className="px-3 pb-3 pt-3">
            {d.history.length ? <ForecastChart history={d.history} forecast={d.forecast} color={color} /> : <div className="py-16 text-center text-muted">No history</div>}
          </div>
          {!d.forecast.length && <Note className="mx-5 mb-5">Not forecast: fewer than 40 mentions, too sparse to model reliably.</Note>}
          {d.explanation && (
            <div className="border-t border-line px-5 py-4">
              <div className="label mb-2">What drives the 6-month forecast (XGBoost SHAP)</div>
              <div className="flex flex-wrap gap-2">{d.explanation.top.map((t) => (
                <span key={t.feature} className="num rounded-md border border-line px-2 py-1 text-[12px] text-muted">{t.feature} <span className={t.contribution >= 0 ? "text-[#86efac]" : "text-[#fca5a5]"}>{t.contribution >= 0 ? "+" : ""}{t.contribution.toFixed(3)}</span></span>))}</div>
            </div>
          )}
        </Card>
        <Card>
          <CardHeader title="Recommended learning sequence" subtitle="Derived from asymmetric co-occurrence: postings asking for this skill usually also ask for the skills before it" />
          <div className="space-y-2 p-5">
            {d.learning_sequence.before.length > 0 && (<><div className="label">Learn first</div><div className="flex flex-wrap gap-1.5">{d.learning_sequence.before.map((s) => <SkillChip key={s} name={s} slug={encodeURIComponent(s)} />)}</div></>)}
            <div className="flex items-center gap-2 py-2"><ArrowRight size={14} className="text-faint" /><span className="rounded-lg border border-primary/40 bg-primary/10 px-3 py-1 text-[13px] font-medium text-[#ddd6fe]">{d.name}</span></div>
            {d.learning_sequence.after.length > 0 && (<><div className="label">Unlocks</div><div className="flex flex-wrap gap-1.5">{d.learning_sequence.after.slice(0, 10).map((s) => <SkillChip key={s} name={s} slug={encodeURIComponent(s)} />)}</div></>)}
            {!d.learning_sequence.before.length && !d.learning_sequence.after.length && <div className="text-[13px] text-muted">No strong prerequisite links in the data.</div>}
          </div>
          <div className="border-t border-line p-5">
            <div className="label mb-2">Taxonomy</div>
            <div className="text-[12.5px] text-muted">Aliases normalised to this skill:</div>
            <div className="mt-1.5 flex flex-wrap gap-1">{d.aliases.slice(0, 14).map((a) => <Badge key={a}>{a}</Badge>)}</div>
            {(d.onet_title || d.esco_label) && <div className="mt-3 text-[12px] text-faint">{d.onet_title && <>O*NET: {d.onet_title}</>}{d.onet_title && d.esco_label && " · "}{d.esco_label && <>ESCO: {d.esco_label}</>}</div>}
          </div>
        </Card>
      </div>

      <div className="mt-5 grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
        <Card className="md:row-span-2 2xl:row-span-1">
          <CardHeader title="Related skills" subtitle="Co-mentioned in the same postings, by NPMI" />
          <ul className="divide-y divide-line px-5 pb-3 pt-2">
            {d.related.slice(0, 10).map((r) => (
              <li key={r.slug} className="py-2">
                <div className="flex items-center justify-between"><Link to={`/app/skills/${r.slug}`} className="text-[13px] font-medium hover:text-primary-2">{r.name}</Link><span className="num text-[11.5px] text-faint">NPMI {r.npmi.toFixed(2)}</span></div>
                <div className="mt-1 flex items-center gap-2"><Meter value={r.p_other_given_this * 100} color={color} /><span className="num w-28 shrink-0 text-right text-[11px] text-faint">{fmtPct(r.p_other_given_this * 100, 0)} also ask</span></div>
              </li>
            ))}
          </ul>
        </Card>
        <Card>
          <CardHeader title="Job roles requiring it" subtitle="% of each role's postings that mention it" />
          <div className="px-3 pb-3 pt-2"><RankBars labelWidth={120} items={(d.stats.roles ?? []).slice(0, 8).map((r) => ({ name: r.role, value: r.prevalence, note: `${r.count} postings` }))} color={color} /></div>
        </Card>
        <Card>
          <CardHeader title="Industry distribution" subtitle="Where postings mentioning it come from" />
          <div className="px-3 pb-3 pt-2"><RankBars labelWidth={120} items={(Array.isArray(d.stats.industries) ? d.stats.industries : []).slice(0, 8).map((r) => ({ name: r.industry, value: r.share, note: `${r.count} postings` }))} color="#0891b2" /></div>
        </Card>
      </div>

      <Card className="mt-5 p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div><div className="text-[15px] font-semibold">O*NET benchmark</div>
            <div className="mt-0.5 text-[12.5px] text-muted">Real U.S. occupational reference data — how widely occupations list this as workplace software. Independent of the posting corpus.</div></div>
          <span className="rounded-full border border-good/30 bg-good/[0.07] px-2.5 py-0.5 text-[11px] font-medium text-[#bbf7d0]">Real reference data</span>
        </div>
        {d.onet ? (
          <>
            <div className="mt-4 grid grid-cols-2 gap-6 md:grid-cols-4">
              <Stat label="Occupations listing it" value={fmtInt(d.onet.occupations)} sub="of 923 in O*NET" />
              <Stat label="Hot Technology" value={fmtPct(d.onet.hot_share * 100, 0)} sub="of those occupations" />
              <Stat label="In Demand" value={fmtInt(d.onet.in_demand_occupations)} sub="occupations flag it" />
              <div><div className="label">O*NET names</div><div className="mt-1 text-[12.5px] leading-relaxed text-[#cbd5e1]">{d.onet.examples.slice(0, 4).join(" · ")}</div></div>
            </div>
            <div className="mt-4 text-[12.5px] text-muted">Example occupations: {d.onet.top_occupations.slice(0, 6).join(", ")}</div>
            <div className="mt-3 text-[11px] text-faint">{d.onet.attribution}</div>
          </>
        ) : <p className="mt-3 text-[13px] text-muted">O*NET's software lists have no entry for this skill — common for concepts and soft skills, which O*NET records as tasks rather than software.</p>}
      </Card>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1.3fr]">
        {d.salary ? (
          <Card className="p-5">
            <div className="text-[15px] font-semibold">Salary association</div>
            <div className="mt-4 grid grid-cols-3 gap-4">
              <Stat label="Median (with skill)" value={fmtMoney(d.salary.median_with_skill)} sub="USD / year" />
              <Stat label="Adjusted difference" value={fmtGrowth(d.salary.premium, 1)} />
              <Stat label="Postings" value={fmtInt(d.salary.n)} sub="with salary" />
            </div>
            <Note className="mt-4">{d.salary.note}</Note>
          </Card>
        ) : <Card className="p-5"><div className="text-[15px] font-semibold">Salary association</div><p className="mt-2 text-[13px] text-muted">Fewer than 60 postings with salary data mention this skill, so no estimate is shown.</p></Card>}
        <Card>
          <CardHeader title="Recent postings" />
          <ul className="divide-y divide-line px-5 pb-3 pt-1">
            {d.recent_jobs.map((j) => (
              <li key={j.id} className="flex items-center justify-between py-2.5 text-[13px]">
                <div className="min-w-0"><div className="truncate font-medium">{j.title}</div><div className="text-[12px] text-faint">{j.company} · {j.location}</div></div>
                <div className="flex shrink-0 items-center gap-2">{j.is_synthetic && <SyntheticBadge />}<span className="text-[12px] text-faint">{fmtDate(j.posted_date)}</span></div>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
