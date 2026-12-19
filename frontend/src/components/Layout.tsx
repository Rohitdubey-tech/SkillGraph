import clsx from "clsx";
import { AnimatePresence, motion } from "framer-motion";
import {
  BarChart3, Bot, BrainCircuit, Briefcase, FileSearch, FileText, LayoutDashboard, LogOut, Menu, Network, Radar,
  Route, Search, Settings, TrendingUp, X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { useApi } from "@/hooks/useApi";
import { Logo } from "./Logo";

const NAV = [
  { group: "Intelligence", items: [
    { to: "/app", label: "Overview", icon: LayoutDashboard, end: true },
    { to: "/app/jobs", label: "Job Market", icon: Briefcase },
    { to: "/app/skills", label: "Skills Intelligence", icon: BarChart3 },
    { to: "/app/emerging", label: "Emerging Skills", icon: Radar },
    { to: "/app/network", label: "SkillGraph Network", icon: Network },
    { to: "/app/forecast", label: "Future Predictions", icon: TrendingUp },
  ] },
  { group: "Career", items: [
    { to: "/app/careers", label: "Career Paths", icon: Route },
    { to: "/app/gap", label: "Skill Gap Analyzer", icon: FileSearch },
    { to: "/app/assistant", label: "AI Assistant", icon: Bot },
  ] },
  { group: "Workspace", items: [
    { to: "/app/reports", label: "Reports", icon: FileText },
    { to: "/app/settings", label: "Settings", icon: Settings },
  ] },
];

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  return (
    <div className="flex h-full flex-col">
      <Link to="/" className="flex h-16 items-center px-5" onClick={onNavigate}><Logo /></Link>
      <nav className="flex-1 space-y-6 overflow-y-auto px-3 pb-4 pt-2">
        {NAV.map((g) => (
          <div key={g.group}>
            <div className="label mb-1.5 px-2.5">{g.group}</div>
            <ul className="space-y-0.5">
              {g.items.map(({ to, label, icon: Icon, end }) => (
                <li key={to}>
                  <NavLink to={to} end={end} onClick={onNavigate}
                    className={({ isActive }) => clsx(
                      "group relative flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13.5px] transition-colors",
                      isActive ? "bg-white/[0.06] text-ink" : "text-muted hover:bg-white/[0.03] hover:text-ink")}>
                    {({ isActive }) => (
                      <>
                        {isActive && <motion.span layoutId="nav-active" className="absolute left-0 top-2 h-5 w-[2px] rounded-full bg-primary" />}
                        <Icon size={16} className={clsx(isActive ? "text-primary-2" : "text-faint group-hover:text-muted")} />
                        {label}
                      </>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>
      <div className="border-t border-line p-3">
        <div className="flex items-center gap-2.5 rounded-lg px-2 py-2">
          <div className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-primary to-secondary text-[12px] font-semibold text-white">
            {(user?.name ?? "G").slice(0, 1)}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[13px] font-medium text-ink">{user?.name ?? "Guest"}</div>
            <div className="truncate text-[11.5px] text-faint">{user?.email ?? "Not signed in"}</div>
          </div>
          {user ? (
            <button className="rounded-md p-1.5 text-faint hover:bg-white/5 hover:text-ink" title="Sign out"
              onClick={() => { logout(); nav("/"); }}><LogOut size={15} /></button>
          ) : (
            <Link to="/login" className="text-[12px] font-medium text-primary-2 hover:underline">Sign in</Link>
          )}
        </div>
      </div>
    </div>
  );
}

function GlobalSearch() {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const nav = useNavigate();
  const { data } = useApi<{ items: { name: string; slug: string; category: string }[] }>(
    q.trim().length >= 1 ? `/api/skills?q=${encodeURIComponent(q.trim())}&page_size=6&sort=demand` : null);
  return (
    <div className="relative w-full max-w-md">
      <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
      <input value={q} onChange={(e) => { setQ(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)} placeholder="Search skills — e.g. RAG, Kubernetes, dbt"
        className="input h-9 pl-9" aria-label="Search skills" />
      {open && q && data?.items?.length ? (
        <div className="absolute z-50 mt-1.5 w-full overflow-hidden rounded-xl border border-line-2 bg-card shadow-2xl">
          {data.items.map((s) => (
            <button key={s.slug} className="flex w-full items-center justify-between px-3 py-2 text-left text-[13px] hover:bg-white/5"
              onMouseDown={() => { nav(`/app/skills/${s.slug}`); setQ(""); }}>
              <span className="text-ink">{s.name}</span><span className="text-[11.5px] text-faint">{s.category}</span>
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function ProvenancePill() {
  const { data } = useApi<{ report: { synthetic_postings: number; real_postings: number; date_range: string[] } }>("/api/meta/pipeline");
  if (!data?.report) return null;
  const syn = data.report.synthetic_postings > 0;
  return (
    <Link to="/app/settings#data" title="Where this data comes from"
      className={clsx("hidden items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-1 text-[11.5px] font-medium sm:inline-flex",
        syn ? "border-warn/30 bg-warn/[0.07] text-[#fde68a]" : "border-good/30 bg-good/[0.07] text-[#bbf7d0]")}>
      <span className={clsx("h-1.5 w-1.5 rounded-full", syn ? "bg-warn" : "bg-good")} />
      {syn ? "Synthetic demo corpus" : "Real postings"}
    </Link>
  );
}

export default function Layout() {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [loc.pathname]);
  return (
    <div className="min-h-screen bg-bg">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[248px] border-r border-line bg-sidebar lg:block"><Sidebar /></aside>
      <AnimatePresence>
        {open && (
          <>
            <motion.div className="fixed inset-0 z-40 bg-black/60 lg:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setOpen(false)} />
            <motion.aside className="fixed inset-y-0 left-0 z-50 w-[260px] border-r border-line bg-sidebar lg:hidden"
              initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }} transition={{ type: "spring", damping: 30, stiffness: 300 }}>
              <button className="absolute right-3 top-4 rounded-md p-1.5 text-faint hover:text-ink" onClick={() => setOpen(false)} aria-label="Close menu"><X size={18} /></button>
              <Sidebar onNavigate={() => setOpen(false)} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>
      <div className="lg:pl-[248px]">
        <header className="no-print sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-line bg-bg/80 px-4 backdrop-blur-md md:px-8">
          <button className="rounded-md p-1.5 text-muted hover:text-ink lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <GlobalSearch />
          <div className="ml-auto flex items-center gap-3">
            <ProvenancePill />
            <Link to="/app/assistant" className="hidden items-center gap-1.5 whitespace-nowrap rounded-lg border border-line px-3 py-1.5 text-[12.5px] text-muted transition hover:border-primary/40 hover:text-ink xl:inline-flex">
              <BrainCircuit size={14} className="text-primary-2" /> Get recommendations
            </Link>
          </div>
        </header>
        <main className="mx-auto max-w-[1400px] px-4 py-7 md:px-8 md:py-9">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
