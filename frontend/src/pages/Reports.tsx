import { Download, FileJson, FileSpreadsheet, FileText, Printer } from "lucide-react";
import { useState } from "react";
import { Button, Card, CardHeader, Delta, ErrorState, Note, PageHeader, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api } from "@/lib/api";
import { fmtInt, fmtMoney, fmtPct } from "@/lib/format";

interface Report {
  title: string; generated_at: string;
  provenance: { sources: Record<string, number>; synthetic_postings: number; real_postings: number; date_range: string[] };
  summary: { postings: number; unique_skills: number; avg_skills_per_job: number; emerging: number };
  top_skills: { skill: string; share: number; growth: number | null }[];
  emerging: { skill: string; share: number; growth: number | null; score: number }[];
  declining: { skill: string; share: number; growth: number | null }[];
  roles: { role: string; postings: number; share: number; growth: number | null; median_salary_usd: number | null }[];
  outlook_6m: { rising: { skill: string; current: number; predicted: number; lower: number; upper: number; direction: string }[] };
  models: { extraction: { precision: number; recall: number; f1: number; requirement_accuracy: number; evaluated_on: string } | null; forecast_best: string; clustering: { k: number; silhouette: number; ari_vs_roles: number } };
  caveats: string[];
}

async function download(fmt: "md" | "csv" | "json") {
  const body = await api<string | object>(`/api/reports/market?format=${fmt}`);
  const text = typeof body === "string" ? body : JSON.stringify(body, null, 2);
  const blob = new Blob([text], { type: fmt === "csv" ? "text/csv" : fmt === "md" ? "text/markdown" : "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `skillgraph-market-report.${fmt}`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function Table({ head, rows }: { head: string[]; rows: React.ReactNode[][] }) {
  return (
    <table className="w-full text-[12.5px]">
      <thead><tr className="text-left text-[11px] uppercase tracking-wide text-faint">{head.map((h, i) => <th key={h} className={`px-3 py-2 font-medium ${i ? "text-right" : ""}`}>{h}</th>)}</tr></thead>
      <tbody className="divide-y divide-line">{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={`px-3 py-2 ${j ? "num text-right text-muted" : "text-ink"}`}>{c}</td>)}</tr>)}</tbody>
    </table>
  );
}

export default function Reports() {
  const { data: r, error, reload } = useApi<Report>("/api/reports/market");
  const [busy, setBusy] = useState<string | null>(null);
  const dl = async (f: "md" | "csv" | "json") => { setBusy(f); try { await download(f); } finally { setBusy(null); } };
  if (error) return <ErrorState message={error} onRetry={reload} />;
  return (
    <div>
      <PageHeader eyebrow="Reports" title="Market Intelligence Report" subtitle="A shareable summary generated from the current pipeline run."
        right={<div className="no-print flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => dl("md")} disabled={!!busy}><FileText size={14} /> Markdown</Button>
          <Button variant="outline" size="sm" onClick={() => dl("csv")} disabled={!!busy}><FileSpreadsheet size={14} /> Skills CSV</Button>
          <Button variant="outline" size="sm" onClick={() => dl("json")} disabled={!!busy}><FileJson size={14} /> JSON</Button>
          <Button size="sm" onClick={() => window.print()}><Printer size={14} /> Print / PDF</Button></div>} />
      {!r ? <Skeleton className="h-[600px]" /> : (
        <div className="space-y-5">
          {r.provenance.synthetic_postings > 0 && <Note tone="warn">Computed on a synthetic demo corpus ({fmtInt(r.provenance.synthetic_postings)} generated postings). Findings describe the simulation, not the real market.</Note>}
          <Card className="grid grid-cols-2 gap-6 p-5 md:grid-cols-5">
            {[["Postings", fmtInt(r.summary.postings)], ["Unique skills", fmtInt(r.summary.unique_skills)], ["Avg skills / posting", r.summary.avg_skills_per_job], ["Emerging skills", r.summary.emerging], ["Data range", r.provenance.date_range?.map((d) => d.slice(0, 7)).join(" → ")]].map(([l, v]) => (
              <div key={l as string}><div className="label">{l}</div><div className="num mt-1 text-[18px] font-semibold">{v}</div></div>))}
          </Card>
          <div className="grid gap-5 lg:grid-cols-2">
            <Card><CardHeader title="Most in-demand skills" subtitle="Recent window share of postings" /><div className="p-2"><Table head={["Skill", "Share", "Growth"]} rows={r.top_skills.map((s) => [s.skill, fmtPct(s.share), <Delta value={s.growth} />])} /></div></Card>
            <div className="space-y-5">
              <Card><CardHeader title="Emerging skills" /><div className="p-2"><Table head={["Skill", "Share", "Growth", "Score"]} rows={r.emerging.map((s) => [s.skill, fmtPct(s.share), <Delta value={s.growth} />, s.score.toFixed(0)])} /></div></Card>
              <Card><CardHeader title="Declining skills" /><div className="p-2"><Table head={["Skill", "Share", "Growth"]} rows={r.declining.map((s) => [s.skill, fmtPct(s.share), <Delta value={s.growth} />])} /></div></Card>
            </div>
          </div>
          <div className="grid gap-5 lg:grid-cols-2">
            <Card><CardHeader title="6-month outlook" subtitle="Forecast with 80% interval" /><div className="p-2"><Table head={["Skill", "Now", "Forecast", "Interval"]} rows={r.outlook_6m.rising.map((s) => [s.skill, fmtPct(s.current), fmtPct(s.predicted), `${s.lower.toFixed(1)}–${s.upper.toFixed(1)}%`])} /></div></Card>
            <Card><CardHeader title="Roles" /><div className="p-2"><Table head={["Role", "Postings", "Share", "Growth", "Median salary"]} rows={r.roles.map((x) => [x.role, fmtInt(x.postings), fmtPct(x.share), <Delta value={x.growth} />, fmtMoney(x.median_salary_usd)])} /></div></Card>
          </div>
          <Card className="p-5">
            <div className="mb-3 text-[15px] font-semibold">Model quality</div>
            <div className="grid gap-4 text-[13px] md:grid-cols-3">
              {r.models.extraction && <div><div className="label">Skill extraction</div><div className="mt-1">F1 {r.models.extraction.f1.toFixed(3)} · P {r.models.extraction.precision.toFixed(3)} · R {r.models.extraction.recall.toFixed(3)}</div><div className="text-[11.5px] text-faint">{r.models.extraction.evaluated_on}</div></div>}
              <div><div className="label">Forecasting</div><div className="mt-1">Selected: {r.models.forecast_best}</div><div className="text-[11.5px] text-faint">rolling-origin backtest, lowest RMSE</div></div>
              <div><div className="label">Clustering</div><div className="mt-1">k={r.models.clustering.k} · silhouette {r.models.clustering.silhouette.toFixed(3)} · ARI {r.models.clustering.ari_vs_roles.toFixed(2)}</div></div>
            </div>
            <ul className="mt-5 space-y-1 border-t border-line pt-4 text-[12.5px] text-muted">{r.caveats.map((c) => <li key={c}>• {c}</li>)}</ul>
            <div className="mt-3 text-[11.5px] text-faint"><Download size={11} className="inline" /> Generated {r.generated_at}</div>
          </Card>
        </div>
      )}
    </div>
  );
}
