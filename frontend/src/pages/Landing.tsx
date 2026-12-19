import { motion } from "framer-motion";
import {
  ArrowRight, BarChart3, BrainCircuit, Database, FileSearch, Filter, GitBranch, LineChart, Network, Radar, ScanText,
  Sparkles, TrendingUp,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { RankBars, Sparkline } from "@/charts/Charts";
import { Logo } from "@/components/Logo";
import { Button, Delta, Note, Skeleton, TrendBadge } from "@/components/ui";
import { useApi } from "@/hooks/useApi";
import { useAuth } from "@/hooks/useAuth";
import { api, type Overview, type RecResult } from "@/lib/api";
import { fmtInt, fmtPct, windowLabel } from "@/lib/format";
import HeroNetwork from "@/visualizations/HeroNetwork";

const fade = { initial: { opacity: 0, y: 14 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.5 } };

function Section({ id, eyebrow, title, sub, children }: { id?: string; eyebrow: string; title: string; sub?: string; children: ReactNode }) {
  return (
    <section id={id} className="mx-auto max-w-6xl px-5 py-20 md:py-24">
      <motion.div {...fade} className="mb-10 max-w-2xl">
        <div className="label mb-3 text-primary-2">{eyebrow}</div>
        <h2 className="text-[28px] font-semibold leading-tight text-ink md:text-[36px]">{title}</h2>
        {sub && <p className="mt-3 text-[15px] leading-relaxed text-muted">{sub}</p>}
      </motion.div>
      {children}
    </section>
  );
}

export default function Landing() {
  const { user, demo } = useAuth();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const { data: ov } = useApi<Overview>("/api/dashboard/overview");
  const { data: outlook } = useApi<{ rising: { skill: string; slug: string; current: number; predicted: number; lower: number; upper: number; direction: string }[] }>("/api/forecast/outlook?horizon=6&limit=6");
  const [rec, setRec] = useState<RecResult | null>(null);
  useEffect(() => {
    api<RecResult>("/api/recommendations/generate", { method: "POST", json: { skills: ["Python", "SQL", "Pandas", "Excel"], target_role: "Data Scientist" } })
      .then(setRec).catch(() => {});
  }, []);

  const enter = async (to: string) => {
    if (!user) { setBusy(true); try { await demo(); } finally { setBusy(false); } }
    nav(to);
  };
  const k = (key: string) => ov?.kpis.find((x) => x.key === key);
  const synthetic = (ov?.provenance.synthetic ?? 0) > 0;

  return (
    <div className="min-h-screen overflow-x-hidden bg-bg">
      {/* nav */}
      <header className="sticky top-0 z-30 border-b border-line/60 bg-bg/75 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-8 px-5">
          <Link to="/"><Logo /></Link>
          <nav className="hidden gap-6 text-[13.5px] text-muted md:flex">
            <a href="#preview" className="hover:text-ink">Intelligence</a>
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#features" className="hover:text-ink">Platform</a>
            <a href="#careers" className="hover:text-ink">Careers</a>
          </nav>
          <div className="ml-auto flex items-center gap-2">
            {user ? <Button size="sm" onClick={() => nav("/app")}>Open dashboard <ArrowRight size={14} /></Button> : (
              <>
                <Link to="/login" className="px-3 text-[13.5px] text-muted hover:text-ink">Sign in</Link>
                <Button size="sm" onClick={() => enter("/app")} disabled={busy}>Get started</Button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* hero */}
      <section className="relative">
        <div className="grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black_30%,transparent_75%)]" />
        <div className="pointer-events-none absolute left-1/2 top-[-180px] h-[480px] w-[900px] -translate-x-1/2 rounded-full bg-primary/[0.13] blur-[120px]" />
        <div className="relative mx-auto grid max-w-6xl items-center gap-10 px-5 pb-16 pt-16 md:pt-24 lg:grid-cols-[1.05fr_1fr]">
          <div>
            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
              className="mb-6 inline-flex items-center gap-2 rounded-full border border-line-2 bg-card/70 px-3 py-1 text-[12.5px] text-muted">
              <Sparkles size={13} className="text-secondary" /> NLP · graph analytics · demand forecasting
            </motion.div>
            <motion.h1 initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, delay: 0.05 }}
              className="text-[42px] font-semibold leading-[1.04] tracking-[-0.03em] text-ink md:text-[60px]">
              Understand the Skills <span className="bg-gradient-to-r from-primary-2 via-[#c4b5fd] to-secondary bg-clip-text text-transparent">Shaping Tomorrow.</span>
            </motion.h1>
            <motion.p initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, delay: 0.12 }}
              className="mt-6 max-w-xl text-[16.5px] leading-relaxed text-muted">
              An AI-powered intelligence platform that analyzes the global job market to uncover emerging skills, predict career trends and help you make smarter learning decisions.
            </motion.p>
            <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, delay: 0.2 }} className="mt-9 flex flex-wrap gap-3">
              <Button size="lg" onClick={() => enter("/app")} disabled={busy}>Explore Intelligence <ArrowRight size={16} /></Button>
              <Button size="lg" variant="outline" onClick={() => enter("/app/gap")} disabled={busy}><FileSearch size={16} /> Analyze My Skills</Button>
            </motion.div>
            <div className="mt-10 grid max-w-lg grid-cols-3 gap-6 border-t border-line pt-6">
              {[["postings", "postings analyzed"], ["skills", "skills tracked"], ["emerging", "emerging technologies"]].map(([key, lab]) => (
                <div key={key}>
                  {ov ? <div className="num font-display text-[24px] font-semibold text-ink">{fmtInt(Number(k(key)?.value))}</div> : <Skeleton className="h-7 w-16" />}
                  <div className="mt-0.5 text-[12px] text-faint">{lab}</div>
                </div>
              ))}
            </div>
          </div>
          <motion.div initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.7, delay: 0.1 }}
            className="relative h-[420px] overflow-hidden rounded-2xl border border-line bg-[#0a0f1c] md:h-[500px]">
            <HeroNetwork />
            <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex items-center justify-between text-[11.5px] text-faint">
              <span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-secondary" /> Live co-occurrence graph from job descriptions</span>
              <span>hover to explore</span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* live preview */}
      <Section id="preview" eyebrow="Live market intelligence" title="What companies are hiring for — measured, not guessed."
        sub={`Every number below comes from the same database and pipeline that powers the app. Window: ${windowLabel(ov?.windows.recent)}.`}>
        {synthetic && <Note tone="warn" className="mb-6 max-w-3xl">This deployment runs on a clearly-labelled <b>synthetic demo corpus</b> generated to exercise the pipeline. Load a real postings dataset to analyse the live market — provenance is tracked per record.</Note>}
        <div className="grid gap-5 lg:grid-cols-[1.25fr_1fr]">
          <motion.div {...fade} className="card p-5">
            <div className="mb-1 text-[15px] font-semibold">Most in-demand technologies</div>
            <div className="mb-3 text-[12.5px] text-muted">Share of recent postings that mention each skill</div>
            {ov ? <RankBars items={ov.top_skills.slice(0, 10).map((s) => ({ name: s.name, value: s.recent_share }))} /> : <Skeleton className="h-[300px]" />}
          </motion.div>
          <motion.div {...fade} transition={{ duration: 0.5, delay: 0.08 }} className="card p-5">
            <div className="mb-1 flex items-center gap-2 text-[15px] font-semibold"><Radar size={16} className="text-primary-2" /> Emerging skills</div>
            <div className="mb-4 text-[12.5px] text-muted">Statistically significant growth from a low base — not just popularity</div>
            <ul className="divide-y divide-line">
              {(ov?.emerging ?? []).slice(0, 6).map((s) => (
                <li key={s.slug} className="flex items-center justify-between py-2.5">
                  <div><div className="text-[13.5px] font-medium text-ink">{s.name}</div><div className="text-[11.5px] text-faint">{s.category}</div></div>
                  <div className="flex items-center gap-4"><span className="num text-[12.5px] text-muted">{fmtPct(s.recent_share)}</span><Delta value={s.growth_rate} /></div>
                </li>
              ))}
              {!ov && [0, 1, 2, 3].map((i) => <li key={i} className="py-2.5"><Skeleton className="h-8" /></li>)}
            </ul>
          </motion.div>
        </div>
        <motion.div {...fade} className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-4">
          {(ov?.top_skills ?? []).slice(0, 8).map((s) => (
            <div key={s.slug} className="card card-hover flex items-center justify-between p-4">
              <div><div className="text-[13.5px] font-medium">{s.name}</div><div className="num mt-0.5 text-[12px] text-faint">{fmtPct(s.recent_share)} of postings</div></div>
              <TrendBadge label={s.trend_label} />
            </div>
          ))}
        </motion.div>
      </Section>

      {/* workforce trends */}
      <Section eyebrow="Future workforce trends" title="Where demand is heading next."
        sub="Forecasts from models evaluated on a rolling backtest, always shown with uncertainty. They are estimates, not certainties.">
        <div className="grid gap-3 md:grid-cols-3">
          {(outlook?.rising ?? []).slice(0, 6).map((r, i) => (
            <motion.div key={r.slug} {...fade} transition={{ duration: 0.45, delay: i * 0.05 }} className="card p-5">
              <div className="flex items-center justify-between"><div className="font-medium">{r.skill}</div><span className="text-[11.5px] text-[#86efac]">{r.direction}</span></div>
              <div className="mt-3 flex items-end gap-2"><span className="num font-display text-[26px] font-semibold">{r.predicted.toFixed(1)}%</span><span className="mb-1 text-[12px] text-faint">in 6 months · now {r.current.toFixed(1)}%</span></div>
              <div className="mt-1 text-[11.5px] text-faint">80% interval {r.lower.toFixed(1)}–{r.upper.toFixed(1)}%</div>
            </motion.div>
          ))}
          {!outlook && [0, 1, 2].map((i) => <Skeleton key={i} className="h-32" />)}
        </div>
      </Section>

      {/* how it works */}
      <Section id="how" eyebrow="How SkillGraph works" title="A real data-science pipeline, end to end.">
        <div className="grid gap-3 md:grid-cols-5">
          {[
            { icon: Database, t: "Collect", d: "Job postings from public datasets and permitted APIs, with provenance on every record." },
            { icon: Filter, t: "Clean", d: "Strip HTML, normalise text, segment sections into requirements vs nice-to-haves." },
            { icon: ScanText, t: "Extract", d: "Taxonomy + context rules, spaCy NER and sentence embeddings map mentions to canonical skills." },
            { icon: GitBranch, t: "Connect", d: "Co-occurrence, NPMI and network centrality reveal how skills cluster into job families." },
            { icon: LineChart, t: "Predict", d: "XGBoost, Random Forest and ARIMA compete in a rolling backtest; the best forecasts with intervals." },
          ].map(({ icon: Icon, t, d }, i) => (
            <motion.div key={t} {...fade} transition={{ duration: 0.45, delay: i * 0.06 }} className="card relative p-5">
              <div className="num mb-4 text-[11px] text-faint">0{i + 1}</div>
              <Icon size={20} className="mb-3 text-secondary" />
              <div className="font-medium">{t}</div>
              <p className="mt-1.5 text-[12.5px] leading-relaxed text-muted">{d}</p>
            </motion.div>
          ))}
        </div>
      </Section>

      {/* features */}
      <Section id="features" eyebrow="Platform" title="Twelve views of the same market.">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[
            { icon: BarChart3, t: "Skill demand analytics", d: "Mentions, share of postings, history, growth, roles and salary association for every skill." },
            { icon: Radar, t: "Emerging skills radar", d: "Growth tested against explicit time windows, with significance and breadth across roles." },
            { icon: Network, t: "SkillGraph network", d: "Interactive D3 graph of co-occurring skills with communities and relationship strength." },
            { icon: TrendingUp, t: "Future predictions", d: "3, 6 and 12-month demand forecasts with intervals, model comparison and SHAP explanations." },
            { icon: FileSearch, t: "Resume gap analyzer", d: "Upload a PDF or DOCX; get match scores, missing skills and the closest real postings." },
            { icon: BrainCircuit, t: "AI career recommendations", d: "Prioritised next skills with the market evidence behind each recommendation." },
          ].map(({ icon: Icon, t, d }, i) => (
            <motion.div key={t} {...fade} transition={{ duration: 0.45, delay: i * 0.05 }} className="card card-hover p-6">
              <div className="mb-4 grid h-10 w-10 place-items-center rounded-xl border border-primary/25 bg-primary/10"><Icon size={18} className="text-primary-2" /></div>
              <div className="font-medium">{t}</div>
              <p className="mt-1.5 text-[13px] leading-relaxed text-muted">{d}</p>
            </motion.div>
          ))}
        </div>
      </Section>

      {/* career showcase */}
      <Section id="careers" eyebrow="Career intelligence" title="From “what's hot” to “what should I learn next”."
        sub="Example: a profile with Python, SQL, Pandas and Excel targeting Data Scientist.">
        <div className="grid gap-5 lg:grid-cols-[1fr_1.4fr]">
          <motion.div {...fade} className="card p-6">
            <div className="label">Profile</div>
            <div className="mt-3 flex flex-wrap gap-1.5">{["Python", "SQL", "Pandas", "Excel"].map((s) => <span key={s} className="rounded-md border border-good/30 bg-good/10 px-2 py-0.5 text-[12px] text-[#bbf7d0]">{s}</span>)}</div>
            <div className="label mt-6">Target role</div>
            <div className="mt-1.5 font-display text-[20px] font-semibold">Data Scientist</div>
            <div className="label mt-6">Market coverage</div>
            <div className="num mt-1 font-display text-[34px] font-semibold text-ink">{rec ? `${rec.coverage.toFixed(0)}%` : "—"}</div>
            <p className="text-[12px] text-faint">of the skill demand in Data Scientist postings, weighted by how often each skill appears</p>
          </motion.div>
          <motion.div {...fade} transition={{ duration: 0.5, delay: 0.08 }} className="card divide-y divide-line">
            {(rec?.recommendations ?? []).slice(0, 4).map((r, i) => (
              <div key={r.skill} className="flex gap-4 p-5">
                <div className="num grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-primary/15 text-[12px] font-semibold text-primary-2">{i + 1}</div>
                <div>
                  <div className="flex items-center gap-2"><span className="font-medium">{r.title}</span><span className="rounded bg-white/5 px-1.5 text-[11px] text-muted">{r.priority}</span></div>
                  <p className="mt-1 text-[12.5px] leading-relaxed text-muted">{r.reason}</p>
                </div>
              </div>
            ))}
            {!rec && <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-12" />)}</div>}
          </motion.div>
        </div>
        <div className="mt-12 flex flex-col items-center gap-4 text-center">
          <h3 className="text-[24px] font-semibold">See the full intelligence workspace.</h3>
          <div className="flex gap-3">
            <Button size="lg" onClick={() => enter("/app")} disabled={busy}>Explore Intelligence <ArrowRight size={16} /></Button>
            <Button size="lg" variant="outline" onClick={() => enter("/app/gap")} disabled={busy}>Analyze My Skills</Button>
          </div>
        </div>
      </Section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-5 py-10 md:flex-row md:items-center md:justify-between">
          <div><Logo /><p className="mt-2 max-w-sm text-[12.5px] text-faint">Job market & future skills intelligence. Forecasts are estimates; match scores are decision support, not hiring predictions.</p></div>
          <div className="flex gap-6 text-[12.5px] text-muted">
            <a href="#how" className="hover:text-ink">Methodology</a><Link to="/app/reports" className="hover:text-ink">Reports</Link>
            <a href="/api/docs" className="hover:text-ink">API</a><Link to="/login" className="hover:text-ink">Sign in</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
