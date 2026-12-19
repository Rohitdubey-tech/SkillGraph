import { motion } from "framer-motion";
import { ArrowRight, Loader2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { LogoMark } from "@/components/Logo";
import { Button } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { login, register, demo } = useAuth();
  const nav = useNavigate();
  const loc = useLocation() as { state?: { from?: string } };
  const dest = loc.state?.from ?? "/app";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setErr(null);
    if (mode === "register" && password.length < 8) return setErr("Password must be at least 8 characters.");
    setBusy("form");
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
      nav(dest);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(null);
    }
  };
  const tryDemo = async () => {
    setBusy("demo");
    try { await demo(); nav(dest); } catch (e) { setErr((e as Error).message); } finally { setBusy(null); }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="flex items-center justify-center px-6 py-12">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-sm">
          <Link to="/" className="mb-10 inline-flex"><LogoMark size={34} /></Link>
          <h1 className="text-[26px] font-semibold">{mode === "login" ? "Welcome back" : "Create your workspace"}</h1>
          <p className="mt-1.5 text-[14px] text-muted">{mode === "login" ? "Sign in to your market intelligence." : "Track skills, save recommendations and analyze resumes."}</p>
          <form onSubmit={submit} className="mt-8 space-y-4" noValidate>
            {mode === "register" && (
              <label className="block"><span className="mb-1.5 block text-[12.5px] text-muted">Name</span>
                <input className="input h-10" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} autoComplete="name" /></label>
            )}
            <label className="block"><span className="mb-1.5 block text-[12.5px] text-muted">Email</span>
              <input className="input h-10" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" /></label>
            <label className="block"><span className="mb-1.5 block text-[12.5px] text-muted">Password</span>
              <input className="input h-10" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
                autoComplete={mode === "login" ? "current-password" : "new-password"} /></label>
            {err && <div role="alert" className="rounded-lg border border-bad/30 bg-bad/10 px-3 py-2 text-[12.5px] text-[#fecaca]">{err}</div>}
            <Button type="submit" size="lg" className="w-full" disabled={!!busy}>
              {busy === "form" ? <Loader2 size={16} className="animate-spin" /> : mode === "login" ? "Sign in" : "Create account"}
            </Button>
          </form>
          <div className="my-6 flex items-center gap-3 text-[11.5px] text-faint"><div className="h-px flex-1 bg-line" />or<div className="h-px flex-1 bg-line" /></div>
          <Button variant="outline" size="lg" className="w-full" onClick={tryDemo} disabled={!!busy}>
            {busy === "demo" ? <Loader2 size={16} className="animate-spin" /> : <>Continue with demo workspace <ArrowRight size={15} /></>}
          </Button>
          <p className="mt-8 text-center text-[13px] text-muted">
            {mode === "login" ? <>New here? <Link className="text-primary-2 hover:underline" to="/register" state={loc.state}>Create an account</Link></>
              : <>Already have an account? <Link className="text-primary-2 hover:underline" to="/login" state={loc.state}>Sign in</Link></>}
          </p>
        </motion.div>
      </div>
      <div className="relative hidden overflow-hidden border-l border-line bg-sidebar lg:block">
        <div className="grid-bg absolute inset-0 opacity-70" />
        <div className="absolute left-1/2 top-1/3 h-[420px] w-[420px] -translate-x-1/2 rounded-full bg-primary/20 blur-[110px]" />
        <div className="relative flex h-full flex-col justify-end p-12">
          <blockquote className="max-w-md">
            <p className="font-display text-[24px] font-medium leading-snug text-ink">“Which skills are growing, which are fading, and what should I learn next?”</p>
            <footer className="mt-4 text-[13px] text-muted">The five questions SkillGraph answers from job-posting evidence.</footer>
          </blockquote>
        </div>
      </div>
    </div>
  );
}
