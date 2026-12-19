import { useMemo, useState } from "react";
import {
  Area, Bar, BarChart, CartesianGrid, Cell, ComposedChart, Line, LineChart, Pie, PieChart, PolarAngleAxis, PolarGrid,
  PolarRadiusAxis, Radar, RadarChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";
import { useNavigate } from "react-router-dom";
import { fmtGrowth, fmtMonth, fmtPct } from "@/lib/format";
import { SERIES } from "@/lib/palette";
import type { FcPoint, HistPoint } from "@/lib/api";
import { TooltipBox } from "./ChartTooltip";

const AXIS = { tickLine: false, axisLine: false, tick: { fill: "#64748b", fontSize: 11 } } as const;

/* ------------------------------------------------------------------ sparkline */
export function Sparkline({ values, color = "#8b5cf6", w = 96, h = 28 }: { values: number[]; color?: string; w?: number; h?: number }) {
  if (!values?.length) return <div style={{ width: w, height: h }} />;
  const min = Math.min(...values), max = Math.max(...values);
  const pts = values.map((v, i) => [(i / (values.length - 1)) * (w - 4) + 2, h - 3 - ((v - min) / (max - min || 1)) * (h - 6)]);
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("");
  const last = pts[pts.length - 1];
  return (
    <svg width={w} height={h} aria-hidden>
      <path d={`${d}L${last[0]},${h}L2,${h}Z`} fill={color} opacity={0.08} />
      <path d={d} fill="none" stroke={color} strokeWidth={1.6} strokeLinejoin="round" />
      <circle cx={last[0]} cy={last[1]} r={2.2} fill={color} />
    </svg>
  );
}

/* ------------------------------------------------------------------ multi-line trends */
export function TrendLines({ series, height = 320, mode = "rolling" }:
  { series: { skill: string; points: { period: string; share: number; rolling: number }[] }[]; height?: number; mode?: "rolling" | "share" }) {
  const keys = series.map((s) => s.skill);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const data = useMemo(() => {
    const byP = new Map<string, Record<string, number | string>>();
    series.forEach((s) => s.points.forEach((p) => {
      const row = byP.get(p.period) ?? { period: p.period };
      row[s.skill] = mode === "rolling" ? p.rolling : p.share;
      byP.set(p.period, row);
    }));
    return [...byP.values()].sort((a, b) => String(a.period).localeCompare(String(b.period)));
  }, [series, mode]);
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-1.5 px-1" role="group" aria-label="Toggle series">
        {keys.map((k, i) => (
          <button key={k} onClick={() => setHidden((h) => { const n = new Set(h); n.has(k) ? n.delete(k) : n.add(k); return n; })}
            className="inline-flex items-center gap-1.5 rounded-md border border-line px-2 py-1 text-[12px] transition hover:border-line-2"
            style={{ opacity: hidden.has(k) ? 0.4 : 1 }} aria-pressed={!hidden.has(k)}>
            <span className="h-2 w-2 rounded-[3px]" style={{ background: SERIES[i % SERIES.length] }} />
            <span className="text-[#cbd5e1]">{k}</span>
          </button>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 8, right: 16, left: -8, bottom: 0 }}>
          <CartesianGrid vertical={false} />
          <XAxis dataKey="period" {...AXIS} tickFormatter={(v) => fmtMonth(v)} minTickGap={28} />
          <YAxis {...AXIS} tickFormatter={(v) => `${v}%`} width={44} />
          <Tooltip cursor={{ stroke: "rgb(148 163 184 / 0.35)", strokeWidth: 1 }}
            content={({ active, payload, label }) => active && payload?.length ? (
              <TooltipBox title={fmtMonth(String(label))}
                rows={[...payload].sort((a, b) => Number(b.value) - Number(a.value)).map((p) => ({ color: String(p.color), label: p.name, value: fmtPct(Number(p.value)) }))}
                footer={mode === "rolling" ? "3-month rolling share of postings" : "monthly share of postings"} />
            ) : null} />
          {keys.map((k, i) => !hidden.has(k) && (
            <Line key={k} type="monotone" dataKey={k} stroke={SERIES[i % SERIES.length]} strokeWidth={2} dot={false}
              activeDot={{ r: 4, strokeWidth: 2, stroke: "#121a2b" }} isAnimationActive animationDuration={900} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

/* ------------------------------------------------------------------ ranked bars */
export function RankBars({ items, height, valueLabel = (v: number) => fmtPct(v), color = "#8b5cf6", onClickKey, labelWidth = 140 }:
  { items: { name: string; value: number; key?: string; note?: string }[]; height?: number; valueLabel?: (v: number) => string; color?: string; onClickKey?: (k: string) => void; labelWidth?: number }) {
  const h = height ?? Math.max(160, items.length * 30 + 20);
  return (
    <ResponsiveContainer width="100%" height={h}>
      <BarChart data={items} layout="vertical" margin={{ top: 4, right: 56, left: 0, bottom: 4 }} barCategoryGap={6}>
        <XAxis type="number" hide domain={[0, "dataMax"]} />
        <YAxis type="category" dataKey="name" {...AXIS} width={labelWidth} tick={{ fill: "#cbd5e1", fontSize: 12 }} interval={0} />
        <Tooltip cursor={{ fill: "rgb(148 163 184 / 0.06)" }}
          content={({ active, payload }) => active && payload?.length ? (
            <TooltipBox title={payload[0].payload.name} rows={[{ color, label: "Value", value: valueLabel(Number(payload[0].value)) }]}
              footer={payload[0].payload.note} />) : null} />
        <Bar dataKey="value" radius={[0, 4, 4, 0]} fill={color} isAnimationActive animationDuration={800}
          label={{ position: "right", fill: "#94a3b8", fontSize: 11.5, formatter: (v: number) => valueLabel(v) }}
          onClick={(d: any) => onClickKey && d?.key && onClickKey(d.key)} style={{ cursor: onClickKey ? "pointer" : "default" }} />
      </BarChart>
    </ResponsiveContainer>
  );
}

/* ------------------------------------------------------------------ donut (max 7 + Other) */
export function Donut({ items, height = 260, centerLabel }: { items: { name: string; value: number }[]; height?: number; centerLabel?: string }) {
  const data = useMemo(() => {
    const sorted = [...items].sort((a, b) => b.value - a.value);
    const head = sorted.slice(0, 7);
    const rest = sorted.slice(7).reduce((s, x) => s + x.value, 0);
    return rest > 0 ? [...head, { name: "Other", value: rest }] : head;
  }, [items]);
  const total = data.reduce((s, d) => s + d.value, 0);
  const colorOf = (n: string, i: number) => (n === "Other" ? "#475569" : SERIES[i]);
  return (
    <div className="flex flex-col items-center gap-5">
      <div className="relative" style={{ width: height, height }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie data={data} dataKey="value" nameKey="name" innerRadius="64%" outerRadius="94%" paddingAngle={1.2} stroke="#121a2b" strokeWidth={2}
              isAnimationActive animationDuration={900}>
              {data.map((d, i) => <Cell key={d.name} fill={colorOf(d.name, i)} />)}
            </Pie>
            <Tooltip content={({ active, payload }) => active && payload?.length ? (
              <TooltipBox rows={[{ color: String(payload[0].payload.fill), label: payload[0].name, value: `${payload[0].value?.toLocaleString()} · ${fmtPct((100 * Number(payload[0].value)) / total)}` }]} />) : null} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 grid place-items-center text-center">
          <div><div className="num text-[22px] font-semibold text-ink">{total.toLocaleString()}</div><div className="text-[11px] text-faint">{centerLabel}</div></div>
        </div>
      </div>
      <ul className="grid w-full grid-cols-2 gap-x-5 gap-y-1.5">
        {data.map((d, i) => (
          <li key={d.name} className="flex items-center justify-between gap-3 text-[12.5px]">
            <span className="flex items-center gap-2 text-[#cbd5e1]"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: colorOf(d.name, i) }} />{d.name}</span>
            <span className="num text-muted">{fmtPct((100 * d.value) / total)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* ------------------------------------------------------------------ radar */
const SHORT: Record<string, string> = { "AI & Machine Learning": "AI & ML", "Cloud Computing": "Cloud", "Data Engineering": "Data Eng.",
  Cybersecurity: "Security", "Software Development": "Software", "Business Intelligence": "BI" };
export function DomainRadar({ data, height = 300 }: { data: { domain: string; emerging: number; demand: number; leaders?: string[] }[]; height?: number }) {
  const rows = data.map((d) => ({ ...d, short: SHORT[d.domain] ?? d.domain }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <RadarChart data={rows} outerRadius="70%" margin={{ top: 8, right: 30, bottom: 8, left: 30 }}>
        <PolarGrid />
        <PolarAngleAxis dataKey="short" tick={{ fill: "#cbd5e1", fontSize: 11.5 }} />
        <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
        <Radar name="Emerging score" dataKey="emerging" stroke={SERIES[0]} fill={SERIES[0]} fillOpacity={0.22} strokeWidth={2} isAnimationActive animationDuration={900} />
        <Radar name="Demand score" dataKey="demand" stroke={SERIES[1]} fill={SERIES[1]} fillOpacity={0.08} strokeWidth={2} isAnimationActive animationDuration={900} />
        <Tooltip content={({ active, payload }) => active && payload?.length ? (
          <TooltipBox title={payload[0].payload.domain} rows={payload.map((p) => ({ color: String(p.color), label: p.name, value: Number(p.value).toFixed(0) }))}
            footer={payload[0].payload.leaders ? `Leaders: ${payload[0].payload.leaders.join(", ")}` : undefined} />) : null} />
      </RadarChart>
    </ResponsiveContainer>
  );
}

/* ------------------------------------------------------------------ salary vs demand */
export function SalaryScatter({ data, height = 300 }: { data: { skill: string; slug: string; share: number; premium: number; n: number; category: string }[]; height?: number }) {
  const nav = useNavigate();
  const pts = data.map((d) => ({ ...d, premiumPct: d.premium * 100 }));
  const top = [...pts].sort((a, b) => Math.abs(b.premiumPct) - Math.abs(a.premiumPct)).slice(0, 5).map((d) => d.skill);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ top: 12, right: 20, bottom: 18, left: -4 }}>
        <CartesianGrid />
        <XAxis type="number" dataKey="share" name="Demand" {...AXIS} tickFormatter={(v) => `${v}%`}
          label={{ value: "share of recent postings", position: "insideBottom", offset: -10, fill: "#64748b", fontSize: 11 }} />
        <YAxis type="number" dataKey="premiumPct" name="Premium" {...AXIS} tickFormatter={(v) => `${v > 0 ? "+" : ""}${v.toFixed(0)}%`} width={48} />
        <ZAxis range={[60, 60]} />
        <ReferenceLine y={0} stroke="rgb(148 163 184 / 0.35)" strokeDasharray="3 3" />
        <Tooltip cursor={false} content={({ active, payload }) => active && payload?.length ? (
          <TooltipBox title={payload[0].payload.skill} rows={[
            { label: "Share of postings", value: fmtPct(payload[0].payload.share) },
            { label: "Salary association", value: fmtGrowth(payload[0].payload.premium, 1) },
            { label: "Salaried postings", value: payload[0].payload.n.toLocaleString() }]}
            footer="Controls: role, seniority, country. Association, not causation." />) : null} />
        <Scatter data={pts} fill={SERIES[0]} stroke="#121a2b" strokeWidth={2} onClick={(d: any) => nav(`/app/skills/${d.slug}`)} style={{ cursor: "pointer" }}
          label={(p: any) => top.includes(p.payload?.skill) ? <text x={p.x + 8} y={p.y + 4} fill="#cbd5e1" fontSize={11}>{p.payload.skill}</text> : <g />} />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

/* ------------------------------------------------------------------ forecast */
export function ForecastChart({ history, forecast, height = 300, color = SERIES[0] }: { history: HistPoint[]; forecast: FcPoint[]; height?: number; color?: string }) {
  const data = useMemo(() => {
    const rows: Record<string, any>[] = history.map((h) => ({ period: h.period, actual: h.rolling, monthly: h.share }));
    if (history.length && forecast.length) {
      const last = rows[rows.length - 1];
      last.predicted = last.actual;
      last.band = [last.actual, last.actual];
    }
    forecast.forEach((f) => rows.push({ period: f.period, predicted: f.predicted, band: [f.lower, f.upper], lower: f.lower, upper: f.upper }));
    return rows;
  }, [history, forecast]);
  const now = history.length ? history[history.length - 1].period : undefined;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="period" {...AXIS} tickFormatter={(v) => fmtMonth(v)} minTickGap={30} />
        <YAxis {...AXIS} tickFormatter={(v) => `${v}%`} width={44} />
        {now && <ReferenceLine x={now} stroke="rgb(148 163 184 / 0.45)" strokeDasharray="4 4" label={{ value: "Forecast →", position: "insideTopRight", fill: "#94a3b8", fontSize: 11 }} />}
        <Tooltip cursor={{ stroke: "rgb(148 163 184 / 0.35)" }} content={({ active, payload, label }) => {
          if (!active || !payload?.length) return null;
          const r = payload[0].payload;
          const rows = r.lower != null
            ? [{ color, label: "Forecast", value: fmtPct(r.predicted, 2) }, { label: "80% interval", value: `${r.lower.toFixed(2)}–${r.upper.toFixed(2)}%` }]
            : [{ color, label: "3-mo rolling", value: fmtPct(r.actual, 2) }, { label: "Monthly", value: fmtPct(r.monthly, 2) }];
          return <TooltipBox title={fmtMonth(String(label))} rows={rows} />;
        }} />
        <Area dataKey="band" stroke="none" fill={color} fillOpacity={0.16} isAnimationActive animationDuration={900} />
        <Line dataKey="monthly" stroke={color} strokeOpacity={0.3} strokeWidth={1} dot={false} isAnimationActive={false} />
        <Line dataKey="actual" stroke={color} strokeWidth={2} dot={false} isAnimationActive animationDuration={900} />
        <Line dataKey="predicted" stroke={color} strokeWidth={2} strokeDasharray="5 4" dot={{ r: 2.5, fill: color, strokeWidth: 0 }} isAnimationActive animationDuration={900} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

/* ------------------------------------------------------------------ cluster map (one highlighted family at a time) */
export function ClusterMap({ points, selected, height = 340 }: { points: { x: number; y: number; cluster: number; role: string }[]; selected: number | null; height?: number }) {
  const fg = points.filter((p) => selected == null || p.cluster === selected);
  const bg = selected == null ? [] : points.filter((p) => p.cluster !== selected);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ top: 8, right: 8, bottom: 8, left: -24 }}>
        <XAxis type="number" dataKey="x" hide />
        <YAxis type="number" dataKey="y" hide />
        <ZAxis range={[14, 14]} />
        <Tooltip cursor={false} content={({ active, payload }) => active && payload?.length ? (
          <TooltipBox rows={[{ label: "Posted role", value: payload[0].payload.role }, { label: "Discovered family", value: `#${payload[0].payload.cluster + 1}` }]} />) : null} />
        <Scatter data={bg} fill="#334155" fillOpacity={0.5} isAnimationActive={false} />
        <Scatter data={fg} fill={SERIES[0]} fillOpacity={selected == null ? 0.45 : 0.85} isAnimationActive={false} />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

export function VolumeBars({ data, height = 120 }: { data: { period: string; postings: number }[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 4, right: 0, left: 0, bottom: 0 }} barCategoryGap={2}>
        <XAxis dataKey="period" hide />
        <Tooltip cursor={{ fill: "rgb(148 163 184 / 0.06)" }} content={({ active, payload, label }) => active && payload?.length ? (
          <TooltipBox title={fmtMonth(String(label))} rows={[{ color: SERIES[2], label: "Postings", value: Number(payload[0].value).toLocaleString() }]} />) : null} />
        <Bar dataKey="postings" fill={SERIES[2]} radius={[3, 3, 0, 0]} isAnimationActive animationDuration={700} />
      </BarChart>
    </ResponsiveContainer>
  );
}
