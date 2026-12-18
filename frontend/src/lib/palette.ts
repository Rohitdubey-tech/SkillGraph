/**
 * Chart palette - validated with the dataviz validator against the card surface #121A2B
 * (dark mode): lightness band, chroma floor, adjacent CVD separation (worst ΔE 9.4),
 * normal-vision floor and 3:1 contrast all pass. Slots are assigned in fixed order and
 * follow the entity, never its rank. Scatter / multi-series forms with all-pairs
 * comparison use at most the first three slots.
 */
export const SERIES = ["#8b5cf6", "#d97706", "#0891b2", "#db2777", "#4d9a0f", "#3b82f6", "#e5484d", "#0d9488"];

export const STATUS = { good: "#22c55e", warning: "#fbb315", serious: "#f18a59", critical: "#dc3c3d" };

export const TREND_STYLE: Record<string, { color: string; bg: string; label: string }> = {
  Emerging: { color: "#c4b5fd", bg: "rgb(139 92 246 / 0.14)", label: "Emerging" },
  Growing: { color: "#86efac", bg: "rgb(34 197 94 / 0.12)", label: "Growing" },
  Core: { color: "#67e8f9", bg: "rgb(34 211 238 / 0.10)", label: "Core" },
  Stable: { color: "#cbd5e1", bg: "rgb(148 163 184 / 0.10)", label: "Stable" },
  Declining: { color: "#fca5a5", bg: "rgb(248 113 113 / 0.12)", label: "Declining" },
  "Insufficient data": { color: "#94a3b8", bg: "rgb(148 163 184 / 0.08)", label: "Low data" },
  "No mentions": { color: "#64748b", bg: "rgb(100 116 139 / 0.08)", label: "No data" },
};

/** stable colour per entity so filtering never repaints survivors */
export function colorFor(key: string, keys: string[]) {
  const i = keys.indexOf(key);
  return SERIES[(i < 0 ? 0 : i) % SERIES.length];
}

export const CATEGORY_COLORS: Record<string, string> = {
  "Programming Languages": "#8b5cf6",
  "Software Development": "#3b82f6",
  "Cloud Platforms": "#0891b2",
  "DevOps & Infrastructure": "#0d9488",
  Databases: "#d97706",
  "Data Engineering": "#b45309",
  "Machine Learning": "#db2777",
  "Generative AI": "#a855f7",
  "Statistics & Math": "#4d9a0f",
  "Data Visualization & BI": "#2563eb",
  Cybersecurity: "#e5484d",
  "Soft Skills": "#64748b",
};
