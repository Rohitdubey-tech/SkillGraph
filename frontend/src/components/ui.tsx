import clsx from "clsx";
import { motion } from "framer-motion";
import { AlertTriangle, ArrowDownRight, ArrowUpRight, Info, Minus, SearchX } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router-dom";
import { fmtGrowth } from "@/lib/format";
import { TREND_STYLE } from "@/lib/palette";

export function Card({ className, children, as: As = "div", ...rest }: { className?: string; children: ReactNode; as?: any } & Record<string, unknown>) {
  return (
    <As className={clsx("card", className)} {...rest}>
      {children}
    </As>
  );
}

export function CardHeader({ title, subtitle, right, className }: { title: ReactNode; subtitle?: ReactNode; right?: ReactNode; className?: string }) {
  return (
    <div className={clsx("flex items-start justify-between gap-4 px-5 pt-5", className)}>
      <div className="min-w-0">
        <h3 className="text-[15px] font-semibold text-ink">{title}</h3>
        {subtitle && <p className="mt-1 text-[12.5px] leading-relaxed text-muted">{subtitle}</p>}
      </div>
      {right && <div className="shrink-0">{right}</div>}
    </div>
  );
}

export function PageHeader({ eyebrow, title, subtitle, right }: { eyebrow?: string; title: string; subtitle?: ReactNode; right?: ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}
      className="mb-7 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
      <div>
        {eyebrow && <div className="label mb-2 text-primary-2">{eyebrow}</div>}
        <h1 className="text-[26px] font-semibold leading-tight text-ink md:text-[30px]">{title}</h1>
        {subtitle && <p className="mt-2 max-w-2xl text-[14px] leading-relaxed text-muted">{subtitle}</p>}
      </div>
      {right}
    </motion.div>
  );
}

type BtnVariant = "primary" | "secondary" | "ghost" | "outline";
export function Button({ variant = "primary", size = "md", className, children, ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: BtnVariant; size?: "sm" | "md" | "lg" }) {
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-150 disabled:cursor-not-allowed disabled:opacity-50",
        size === "sm" && "h-8 px-3 text-[13px]", size === "md" && "h-9 px-4 text-sm", size === "lg" && "h-11 px-5 text-[15px]",
        variant === "primary" && "bg-primary text-white shadow-[0_0_0_1px_rgb(167_139_250/0.4),0_8px_24px_-8px_rgb(139_92_246/0.6)] hover:bg-[#7c4ff0]",
        variant === "secondary" && "bg-raise text-ink hover:bg-[#243252]",
        variant === "outline" && "border border-line-2 text-ink hover:border-primary/50 hover:bg-primary/5",
        variant === "ghost" && "text-muted hover:bg-white/5 hover:text-ink",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
}

export function Badge({ children, color, className }: { children: ReactNode; color?: string; className?: string }) {
  return (
    <span className={clsx("inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[11px] font-medium leading-4", className)}
      style={color ? { color, borderColor: `${color}40`, background: `${color}14` } : undefined}>
      {children}
    </span>
  );
}

export function TrendBadge({ label }: { label: string | null }) {
  if (!label) return null;
  const s = TREND_STYLE[label] ?? TREND_STYLE.Stable;
  return (
    <span className="inline-flex items-center rounded-md px-1.5 py-0.5 text-[11px] font-medium" style={{ color: s.color, background: s.bg }}>
      {s.label}
    </span>
  );
}

/** growth with icon + sign (never colour alone) */
export function Delta({ value, suffix, className, neutralBand = 0.02 }: { value: number | null | undefined; suffix?: string; className?: string; neutralBand?: number }) {
  if (value == null) return <span className={clsx("text-faint", className)}>—</span>;
  const up = value > neutralBand, down = value < -neutralBand;
  const Icon = up ? ArrowUpRight : down ? ArrowDownRight : Minus;
  return (
    <span className={clsx("num inline-flex items-center gap-0.5 font-medium", up ? "text-[#86efac]" : down ? "text-[#fca5a5]" : "text-muted", className)}>
      <Icon size={13} strokeWidth={2.4} aria-hidden />
      {fmtGrowth(value)}
      {suffix && <span className="ml-1 font-normal text-faint">{suffix}</span>}
    </span>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("skeleton", className)} />;
}

export function CardSkeleton({ h = 280 }: { h?: number }) {
  return (
    <Card className="p-5">
      <Skeleton className="mb-2 h-4 w-40" />
      <Skeleton className="mb-6 h-3 w-64" />
      <div className="skeleton w-full" style={{ height: h }} />
    </Card>
  );
}

export function EmptyState({ title, body, icon: Icon = SearchX, action }: { title: string; body?: ReactNode; icon?: any; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-4 grid h-12 w-12 place-items-center rounded-2xl border border-line bg-sidebar">
        <Icon size={20} className="text-primary-2" />
      </div>
      <div className="text-[15px] font-medium text-ink">{title}</div>
      {body && <div className="mt-1.5 max-w-sm text-[13px] leading-relaxed text-muted">{body}</div>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <EmptyState icon={AlertTriangle} title="Something went wrong" body={message}
      action={onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Try again</Button>} />
  );
}

export function Note({ children, tone = "info", className }: { children: ReactNode; tone?: "info" | "warn"; className?: string }) {
  return (
    <div className={clsx("flex gap-2.5 rounded-lg border px-3.5 py-2.5 text-[12.5px] leading-relaxed",
      tone === "info" ? "border-secondary/20 bg-secondary/[0.05] text-[#a5f3fc]" : "border-warn/25 bg-warn/[0.06] text-[#fde68a]", className)}>
      {tone === "info" ? <Info size={15} className="mt-0.5 shrink-0" /> : <AlertTriangle size={15} className="mt-0.5 shrink-0" />}
      <div>{children}</div>
    </div>
  );
}

export function Segmented<T extends string | number>({ value, options, onChange, size = "md" }:
  { value: T; options: { value: T; label: ReactNode }[]; onChange: (v: T) => void; size?: "sm" | "md" }) {
  return (
    <div className="inline-flex rounded-lg border border-line bg-sidebar p-0.5" role="tablist">
      {options.map((o) => (
        <button key={String(o.value)} role="tab" aria-selected={o.value === value} onClick={() => onChange(o.value)}
          className={clsx("relative rounded-md font-medium transition-colors", size === "sm" ? "px-2.5 py-1 text-[12px]" : "px-3 py-1.5 text-[13px]",
            o.value === value ? "text-ink" : "text-faint hover:text-muted")}>
          {o.value === value && <motion.span layoutId={`seg-${options.map((x) => x.value).join()}`} className="absolute inset-0 rounded-md bg-raise" transition={{ duration: 0.2 }} />}
          <span className="relative">{o.label}</span>
        </button>
      ))}
    </div>
  );
}

export function Select({ value, onChange, options, placeholder, className }:
  { value: string; onChange: (v: string) => void; options: (string | { value: string; label: string })[]; placeholder?: string; className?: string }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} className={clsx("input cursor-pointer appearance-none pr-8", className)}
      style={{ backgroundImage: "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' fill='none' stroke='%2364748b' stroke-width='2'%3E%3Cpath d='M3 4.5 6 7.5 9 4.5'/%3E%3C/svg%3E\")", backgroundRepeat: "no-repeat", backgroundPosition: "right 10px center" }}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((o) => typeof o === "string" ? <option key={o} value={o}>{o}</option> : <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  );
}

export function SkillChip({ name, slug, tone = "default", onRemove }: { name: string; slug?: string; tone?: "default" | "required" | "preferred" | "have" | "missing"; onRemove?: () => void }) {
  const cls = clsx("inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[12px] font-medium transition-colors",
    tone === "default" && "border-line bg-white/[0.03] text-[#cbd5e1] hover:border-line-2",
    tone === "required" && "border-primary/35 bg-primary/10 text-[#ddd6fe]",
    tone === "preferred" && "border-dashed border-secondary/40 bg-transparent text-[#a5f3fc]",
    tone === "have" && "border-good/30 bg-good/10 text-[#bbf7d0]",
    tone === "missing" && "border-bad/30 bg-bad/10 text-[#fecaca]");
  const body = (
    <>
      {name}
      {onRemove && (
        <button onClick={(e) => { e.preventDefault(); onRemove(); }} className="ml-0.5 text-faint hover:text-ink" aria-label={`Remove ${name}`}>×</button>
      )}
    </>
  );
  return slug && !onRemove ? <Link to={`/app/skills/${slug}`} className={cls}>{body}</Link> : <span className={cls}>{body}</span>;
}

export function Meter({ value, max = 100, color = "#8b5cf6", className }: { value: number; max?: number; color?: string; className?: string }) {
  return (
    <div className={clsx("h-1.5 w-full overflow-hidden rounded-full bg-white/[0.06]", className)}>
      <motion.div className="h-full rounded-full" style={{ background: color }} initial={{ width: 0 }}
        animate={{ width: `${Math.max(0, Math.min(100, (100 * value) / max))}%` }} transition={{ duration: 0.7, ease: "easeOut" }} />
    </div>
  );
}

export function Stat({ label, value, sub }: { label: string; value: ReactNode; sub?: ReactNode }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="num mt-1 text-[20px] font-semibold text-ink">{value}</div>
      {sub && <div className="mt-0.5 text-[12px] text-muted">{sub}</div>}
    </div>
  );
}

export function SyntheticBadge() {
  return (
    <span title="Generated demo record — not a real job posting" className="inline-flex items-center rounded border border-warn/30 bg-warn/[0.08] px-1.5 text-[10.5px] font-medium uppercase tracking-wide text-[#fde68a]">
      Synthetic
    </span>
  );
}
