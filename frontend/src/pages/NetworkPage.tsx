import { AnimatePresence, motion } from "framer-motion";
import { Maximize2, Minus, Plus, Search, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Card, Delta, ErrorState, Meter, PageHeader, Select, SkillChip, Skeleton, Stat, TrendBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { qs } from "@/lib/api";
import { fmtInt, fmtPct } from "@/lib/format";
import { CATEGORY_COLORS } from "@/lib/palette";
import SkillNetwork, { type GLink, type GNode, type NetworkHandle } from "@/visualizations/SkillNetwork";

interface Graph { nodes: GNode[]; links: GLink[]; method: string }
interface Detail {
  name: string; slug: string; description: string; category: string; recent_share: number; growth_rate: number | null; trend_label: string;
  demand_score: number; stats: { roles?: { role: string; prevalence: number }[] };
  related: { name: string; slug: string; npmi: number; count: number; p_other_given_this: number }[];
  learning_sequence: { before: string[]; after: string[] };
}

export default function NetworkPage() {
  const [params] = useSearchParams();
  const [category, setCategory] = useState("");
  const [minNpmi, setMinNpmi] = useState(0.12);
  const [topK, setTopK] = useState(5);
  const [q, setQ] = useState("");
  const [selected, setSelected] = useState<string | null>(params.get("focus"));
  const ref = useRef<NetworkHandle>(null);
  const { data, error, reload } = useApi<Graph>(`/api/skills/network${qs({ category, min_npmi: minNpmi, max_nodes: 120, top_k: topK })}`);
  const { data: detail } = useApi<Detail>(selected ? `/api/skills/${selected}` : null);
  const matches = useMemo(() => (q && data ? data.nodes.filter((n) => n.name.toLowerCase().includes(q.toLowerCase())).slice(0, 6) : []), [q, data]);
  const cats = useMemo(() => [...new Set((data?.nodes ?? []).map((n) => n.category))].sort(), [data]);

  useEffect(() => {
    const f = params.get("focus");
    if (f && data) setTimeout(() => ref.current?.focus(f), 900);
  }, [data, params]);

  const pick = (id: string) => { setSelected(id); setQ(""); setTimeout(() => ref.current?.focus(id), 50); };

  return (
    <div>
      <PageHeader eyebrow="Signature view" title="SkillGraph Network"
        subtitle="How skills travel together in real job descriptions. Every edge is a measured co-occurrence — node size is demand, colour is category, edge thickness is association strength (NPMI)." />
      <Card className="relative overflow-hidden">
        <div className="absolute left-4 right-4 top-4 z-10 flex flex-wrap items-start gap-2">
          <div className="relative w-64">
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
            <input className="input bg-sidebar/90 pl-9 backdrop-blur" placeholder="Find a skill…" value={q} onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && matches[0] && pick(matches[0].id)} />
            {matches.length > 0 && (
              <div className="absolute mt-1 w-full overflow-hidden rounded-lg border border-line-2 bg-card shadow-2xl">
                {matches.map((m) => <button key={m.id} onClick={() => pick(m.id)} className="block w-full px-3 py-1.5 text-left text-[13px] hover:bg-white/5">{m.name}</button>)}
              </div>
            )}
          </div>
          <Select className="w-52 bg-sidebar/90" value={category} onChange={(v) => { setCategory(v); setSelected(null); }} options={Object.keys(CATEGORY_COLORS)} placeholder="All categories" />
          <label className="flex h-9 items-center gap-2 rounded-lg border border-line bg-sidebar/90 px-3 text-[12px] text-muted">
            Min strength
            <input type="range" min={0} max={0.5} step={0.02} value={minNpmi} onChange={(e) => setMinNpmi(+e.target.value)} className="w-24 accent-[#8b5cf6]" aria-label="Minimum NPMI" />
            <span className="num w-8 text-ink">{minNpmi.toFixed(2)}</span>
          </label>
          <label className="flex h-9 items-center gap-2 rounded-lg border border-line bg-sidebar/90 px-3 text-[12px] text-muted">
            Links / skill
            <input type="range" min={1} max={15} step={1} value={topK} onChange={(e) => setTopK(+e.target.value)} className="w-20 accent-[#8b5cf6]" aria-label="Links kept per skill" />
            <span className="num w-5 text-ink">{topK}</span>
          </label>
          <div className="ml-auto flex gap-1">
            {[{ i: Plus, f: () => ref.current?.zoom(1.3), l: "Zoom in" }, { i: Minus, f: () => ref.current?.zoom(0.77), l: "Zoom out" }, { i: Maximize2, f: () => { ref.current?.reset(); setSelected(null); }, l: "Reset view" }].map(({ i: I, f, l }) => (
              <button key={l} onClick={f} title={l} aria-label={l} className="grid h-9 w-9 place-items-center rounded-lg border border-line bg-sidebar/90 text-muted hover:text-ink"><I size={15} /></button>
            ))}
          </div>
        </div>
        {error ? <ErrorState message={error} onRetry={reload} /> : !data ? <Skeleton className="h-[680px] rounded-none" /> : (
          <div className="bg-[#0a0f1c]">
            <SkillNetwork ref={ref} nodes={data.nodes} links={data.links} selected={selected} onSelect={setSelected} height={680} />
          </div>
        )}
        <div className="flex flex-wrap gap-x-4 gap-y-1.5 border-t border-line px-5 py-3">
          {cats.map((c) => <button key={c} onClick={() => setCategory(category === c ? "" : c)} className="flex items-center gap-1.5 text-[11.5px] text-muted hover:text-ink"><span className="h-2.5 w-2.5 rounded-full" style={{ background: CATEGORY_COLORS[c] }} />{c}</button>)}
          {data && <span className="ml-auto text-[11.5px] text-faint">{data.nodes.length} skills · {data.links.length} relationships</span>}
        </div>

        <AnimatePresence>
          {selected && (
            <motion.aside initial={{ x: 380, opacity: 0 }} animate={{ x: 0, opacity: 1 }} exit={{ x: 380, opacity: 0 }} transition={{ type: "spring", damping: 30, stiffness: 300 }}
              className="absolute bottom-14 right-4 top-16 z-20 w-[340px] overflow-y-auto rounded-xl border border-line-2 bg-card/95 p-5 shadow-2xl backdrop-blur">
              <button onClick={() => setSelected(null)} className="absolute right-3 top-3 rounded-md p-1 text-faint hover:text-ink" aria-label="Close panel"><X size={16} /></button>
              {!detail || detail.slug !== selected ? <div className="space-y-3"><Skeleton className="h-6 w-40" /><Skeleton className="h-16" /><Skeleton className="h-40" /></div> : (
                <div>
                  <div className="text-[11.5px] text-faint">{detail.category}</div>
                  <div className="mt-0.5 flex items-center gap-2"><h3 className="text-[19px] font-semibold">{detail.name}</h3><TrendBadge label={detail.trend_label} /></div>
                  <p className="mt-1.5 text-[12.5px] leading-relaxed text-muted">{detail.description}</p>
                  <div className="mt-4 grid grid-cols-3 gap-3">
                    <Stat label="Demand" value={detail.demand_score.toFixed(0)} sub="score /100" />
                    <Stat label="Share" value={fmtPct(detail.recent_share)} />
                    <Stat label="Growth" value={<Delta value={detail.growth_rate} className="text-[16px]" />} />
                  </div>
                  <div className="label mt-5 mb-2">Strongest relationships</div>
                  <ul className="space-y-2">
                    {detail.related.slice(0, 7).map((r) => (
                      <li key={r.slug}>
                        <button className="flex w-full items-center justify-between text-left text-[12.5px] hover:text-primary-2" onClick={() => pick(r.slug)}><span>{r.name}</span><span className="num text-faint">{fmtInt(r.count)} co-mentions</span></button>
                        <Meter value={r.npmi * 100} className="mt-1" />
                      </li>
                    ))}
                  </ul>
                  <div className="label mt-5 mb-2">Job roles</div>
                  <div className="flex flex-wrap gap-1.5">{(detail.stats.roles ?? []).slice(0, 5).map((r) => <span key={r.role} className="rounded-md border border-line px-2 py-0.5 text-[12px] text-muted">{r.role} <span className="num text-faint">{r.prevalence.toFixed(0)}%</span></span>)}</div>
                  <div className="label mt-5 mb-2">Recommended learning sequence</div>
                  <div className="flex flex-wrap items-center gap-1.5 text-[12px]">
                    {detail.learning_sequence.before.slice(0, 4).map((s) => <SkillChip key={s} name={s} />)}
                    {detail.learning_sequence.before.length > 0 && <span className="text-faint">→</span>}
                    <SkillChip name={detail.name} tone="required" />
                    {detail.learning_sequence.after.length > 0 && <span className="text-faint">→</span>}
                    {detail.learning_sequence.after.slice(0, 4).map((s) => <SkillChip key={s} name={s} />)}
                  </div>
                  <Link to={`/app/skills/${detail.slug}`} className="mt-5 inline-block text-[12.5px] text-primary-2 hover:underline">Open full skill profile →</Link>
                </div>
              )}
            </motion.aside>
          )}
        </AnimatePresence>
      </Card>
      {data && <p className="mt-3 text-[12px] text-faint">{data.method} Drag nodes, scroll to zoom, click a skill to highlight its neighbourhood.</p>}
    </div>
  );
}
