export const fmtInt = (n: number | null | undefined) => (n == null ? "—" : Math.round(n).toLocaleString("en-US"));

export const fmtPct = (n: number | null | undefined, digits = 1) => (n == null ? "—" : `${n.toFixed(digits)}%`);

/** growth stored as a ratio (0.25 = +25%) */
export const fmtGrowth = (r: number | null | undefined, digits = 0) =>
  r == null ? "—" : `${r >= 0 ? "+" : "−"}${Math.abs(r * 100).toFixed(digits)}%`;

export const fmtMoney = (n: number | null | undefined, compact = true) =>
  n == null
    ? "—"
    : compact
      ? `$${n >= 1000 ? `${Math.round(n / 1000)}k` : Math.round(n)}`
      : `$${Math.round(n).toLocaleString("en-US")}`;

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const fmtMonth = (iso: string, withYear = true) => {
  const [y, m] = iso.split("-");
  return withYear ? `${MONTHS[+m - 1]} ’${y.slice(2)}` : MONTHS[+m - 1];
};
export const fmtDate = (iso: string) => {
  const d = new Date(iso + (iso.length === 10 ? "T00:00:00" : ""));
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
};
export const windowLabel = (w?: string[]) => (w && w.length ? `${fmtMonth(w[0])} – ${fmtMonth(w[w.length - 1])}` : "—");

export const localSalary = (min: number | null, max: number | null, cur: string | null) => {
  if (min == null || max == null || !cur) return null;
  const sym: Record<string, string> = { USD: "$", GBP: "£", EUR: "€", INR: "₹", CAD: "C$", SGD: "S$" };
  const s = sym[cur] ?? `${cur} `;
  if (cur === "INR") return `${s}${(min / 1e5).toFixed(0)}–${(max / 1e5).toFixed(0)} LPA`;
  return `${s}${Math.round(min / 1000)}k–${Math.round(max / 1000)}k`;
};
