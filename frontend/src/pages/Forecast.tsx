import { AlertTriangle, TrendingDown, TrendingUp } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { TooltipBox } from "@/charts/ChartTooltip";
import { ForecastChart } from "@/charts/Charts";
import SkillPicker from "@/components/SkillPicker";
import { Card, CardHeader, Delta, ErrorState, Note, PageHeader, Segmented, Skeleton } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { api, type FcPoint, type HistPoint } from "@/lib/api";
import { fmtMonth } from "@/lib/format";
import { SERIES } from "@/lib/palette";

interface FcResult { skill: string; slug: string; available: boolean; reason?: string; history: HistPoint[]; forecast: FcPoint[]; current_level: number; expected_change: number; direction: string; model: string; model_error?: { mae: number; rmse: number; mape: number | null } }
interface Models {
  metrics: { best_model: string; selection: string; target: string; origins: string[]; history_months: number; max_horizon: number; mape_note: string; interval: string;
    models: Record<string, Record<string, { mae: number; rmse: number; mape: number | null; n: number }>> };
  explainability: { method: string; global: Record<string, number>; feature_help: Record<string, string> };
  caveat: string;
}
interface Outlook { rising: OutRow[]; falling: OutRow[]; caveat: string }
interface OutRow { skill: string; slug: string; category: string; current: number; predicted: number; lower: number; upper: number; change: number; direction: string }

export default function Forecast() {
  const [skills, setSkills] = useState(["RAG", "AI Agents", "Kubernetes", "Hadoop"]);
  const [horizon, setHorizon] = useState(12);
  const [res, setRes] = useState<{ results: FcResult[]; caveat: string } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { data: models } = useApi<Models>("/api/forecast/models");
  const { data: outlook } = useApi<Outlook>(`/api/forecast/outlook?horizon=${Math.min(horizon, 12)}&limit=8`);

  useEffect(() => {
    if (!skills.length) { setRes(null); return; }
    setErr(null);
    api<{ results: FcResult[]; caveat: string }>("/api/forecast/skills", { method: "POST", json: { skills: skills.slice(0, 8), horizon } })
      .then(setRes).catch((e) => setErr(e.message));
  }, [skills, horizon]);

  const modelRows = models ? Object.entries(models.metrics.models).sort((a, b) => a[1].overall.rmse - b[1].overall.rmse) : [];
  const naive = models?.metrics.models["Naive (persistence)"]?.overall.rmse;
  const shap = models ? Object.entries(models.explainability.global).slice(0, 8).map(([k, v]) => ({ feature: k, value: v, help: models.explainability.feature_help[k] })) : [];

  return (
    <div>
      <PageHeader eyebrow="Predictive analytics" title="Future Skills Prediction"
        subtitle="Estimated share of postings mentioning each skill over the next 3, 6 and 12 months — with prediction intervals, model comparison and explanations."
        right={<Segmented value={horizon} onChange={setHorizon} options={[{ value: 3, label: "3 months" }, { value: 6, label: "6 months" }, { value: 12, label: "12 months" }]} />} />
      <Note tone="warn" className="mb-5">{models?.caveat ?? "Forecasts are estimates, not certainties."} Bands show the 80% prediction interval from backtest errors; wider bands mean less certainty.</Note>

      <Card className="mb-5 p-4"><div className="label mb-2">Skills to forecast (up to 8)</div><SkillPicker value={skills} onChange={setSkills} max={8} /></Card>
      {err && <ErrorState message={err} />}
      <div className="grid gap-5 lg:grid-cols-2">
        {!res && skills.length > 0 && !err && [0, 1].map((i) => <Skeleton key={i} className="h-[380px]" />)}
        {res?.results.map((r, i) => (
          <Card key={r.slug}>
            <CardHeader title={<Link to={`/app/skills/${r.slug}`} className="hover:text-primary-2">{r.skill}</Link>}
              subtitle={r.available ? `${r.model} · now ${r.current_level.toFixed(2)}% → ${r.forecast[r.forecast.length - 1].predicted.toFixed(2)}% by ${fmtMonth(r.forecast[r.forecast.length - 1].period)}` : r.reason}
              right={r.available && (
                <div className="text-right">
                  <div className={`flex items-center justify-end gap-1 text-[12.5px] font-medium ${r.direction.includes("growth") || r.direction.includes("up") ? "text-[#86efac]" : r.direction.includes("decline") || r.direction.includes("down") ? "text-[#fca5a5]" : "text-muted"}`}>
                    {r.direction.includes("growth") || r.direction.includes("up") ? <TrendingUp size={14} /> : r.direction.includes("decline") || r.direction.includes("down") ? <TrendingDown size={14} /> : null}{r.direction}
                  </div>
                  <Delta value={r.expected_change} className="text-[12px]" />
                </div>)} />
            <div className="px-3 pb-2 pt-3">{r.available ? <ForecastChart history={r.history} forecast={r.forecast} color={SERIES[i % SERIES.length]} height={260} /> : <div className="py-16 text-center text-[13px] text-muted">{r.reason}</div>}</div>
            {r.model_error && <div className="num border-t border-line px-5 py-2.5 text-[11.5px] text-faint">Backtest error at this horizon: MAE {r.model_error.mae.toFixed(2)} pp · RMSE {r.model_error.rmse.toFixed(2)} pp{r.model_error.mape != null ? ` · MAPE ${r.model_error.mape.toFixed(0)}%` : ""}</div>}
          </Card>
        ))}
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        {(["rising", "falling"] as const).map((k) => (
          <Card key={k}>
            <CardHeader title={k === "rising" ? `Expected to grow · ${horizon} mo` : `Expected to decline · ${horizon} mo`} subtitle="Only directions supported by the forecast. “Likely” = the whole 80% interval is above/below today." />
            <ul className="divide-y divide-line px-5 pb-3 pt-1">
              {(outlook?.[k] ?? []).map((r) => (
                <li key={r.slug} className="flex items-center justify-between py-2.5 text-[13px]">
                  <div><Link to={`/app/skills/${r.slug}`} className="font-medium hover:text-primary-2">{r.skill}</Link><div className="text-[11.5px] text-faint">{r.direction} · interval {r.lower.toFixed(1)}–{r.upper.toFixed(1)}%</div></div>
                  <div className="text-right"><div className="num">{r.current.toFixed(1)}% → {r.predicted.toFixed(1)}%</div><Delta value={r.change} className="text-[12px]" /></div>
                </li>
              ))}
              {outlook && outlook[k].length === 0 && <li className="py-6 text-center text-[13px] text-muted">No skill has a supported {k === "rising" ? "rise" : "decline"} at this horizon.</li>}
            </ul>
          </Card>
        ))}
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-[1.3fr_1fr]">
        <Card>
          <CardHeader title="Model performance (rolling-origin backtest)" subtitle={models ? `${models.metrics.target}. Origins: ${models.metrics.origins.map((o) => fmtMonth(o)).join(", ")}. Selection: ${models.metrics.selection}.` : ""} />
          <div className="overflow-x-auto p-2">
            <table className="w-full min-w-[560px] text-[12.5px]">
              <thead><tr className="text-left text-[11px] uppercase tracking-wide text-faint"><th className="px-3 py-2 font-medium">Model</th><th className="px-3 py-2 text-right font-medium">MAE (pp)</th><th className="px-3 py-2 text-right font-medium">RMSE (pp)</th><th className="px-3 py-2 text-right font-medium">MAPE</th><th className="px-3 py-2 text-right font-medium">RMSE 1–3m</th><th className="px-3 py-2 text-right font-medium">RMSE 7–12m</th><th className="px-3 py-2 text-right font-medium">vs naive</th></tr></thead>
              <tbody className="divide-y divide-line">
                {modelRows.map(([name, m]) => (
                  <tr key={name} className={name === models?.metrics.best_model ? "bg-primary/[0.06]" : ""}>
                    <td className="px-3 py-2 font-medium">{name}{name === models?.metrics.best_model && <span className="ml-2 rounded bg-primary/20 px-1.5 text-[10.5px] text-[#ddd6fe]">selected</span>}</td>
                    <td className="num px-3 py-2 text-right">{m.overall.mae.toFixed(3)}</td><td className="num px-3 py-2 text-right">{m.overall.rmse.toFixed(3)}</td>
                    <td className="num px-3 py-2 text-right">{m.overall.mape?.toFixed(1)}%</td><td className="num px-3 py-2 text-right text-muted">{m["1-3 months"].rmse.toFixed(3)}</td>
                    <td className="num px-3 py-2 text-right text-muted">{m["7-12 months"].rmse.toFixed(3)}</td>
                    <td className="px-3 py-2 text-right">{naive ? <Delta value={(m.overall.rmse - naive) / naive} /> : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {models && <p className="px-3 pb-2 pt-3 text-[11.5px] text-faint">{models.metrics.mape_note}. pp = percentage points of posting share. Negative “vs naive” = lower error than carrying today's level forward.</p>}
          </div>
        </Card>
        <Card>
          <CardHeader title="Feature importance (SHAP)" subtitle={models?.explainability.method} />
          <div className="px-3 pb-3 pt-2">
            {models ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={shap} layout="vertical" margin={{ top: 4, right: 40, left: 0, bottom: 0 }}>
                  <XAxis type="number" hide /><YAxis type="category" dataKey="feature" width={96} tickLine={false} axisLine={false} tick={{ fill: "#cbd5e1", fontSize: 12 }} />
                  <Tooltip cursor={{ fill: "rgb(148 163 184 / 0.06)" }} content={({ active, payload }) => active && payload?.length ? <TooltipBox title={payload[0].payload.feature} rows={[{ color: SERIES[0], label: "mean |SHAP|", value: Number(payload[0].value).toFixed(4) }]} footer={payload[0].payload.help} /> : null} />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]} label={{ position: "right", fill: "#94a3b8", fontSize: 11, formatter: (v: number) => v.toFixed(3) }}>
                    {shap.map((s) => <Cell key={s.feature} fill={SERIES[0]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : <Skeleton className="h-[300px]" />}
          </div>
        </Card>
      </div>
      {models && models.metrics.history_months < 24 && <Note tone="warn" className="mt-5"><AlertTriangle size={14} className="inline" /> Less than two years of history: seasonality estimates are weak.</Note>}
    </div>
  );
}
