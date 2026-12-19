import { Plus } from "lucide-react";
import { useState } from "react";
import { useApi, useDebounced } from "@/hooks/useApi";
import { SkillChip } from "./ui";

/** Multi-select skill input with autocomplete against the canonical taxonomy. */
export default function SkillPicker({ value, onChange, placeholder = "Add a skill (e.g. Pandas)", max = 40 }:
  { value: string[]; onChange: (v: string[]) => void; placeholder?: string; max?: number }) {
  const [q, setQ] = useState("");
  const [focus, setFocus] = useState(false);
  const dq = useDebounced(q, 150);
  const { data } = useApi<{ items: { name: string; category: string }[] }>(dq.trim() ? `/api/skills?q=${encodeURIComponent(dq.trim())}&page_size=8&include_unseen=true` : null);
  const add = (s: string) => {
    const v = s.trim();
    if (v && !value.some((x) => x.toLowerCase() === v.toLowerCase()) && value.length < max) onChange([...value, v]);
    setQ("");
  };
  const options = (data?.items ?? []).filter((o) => !value.includes(o.name));
  return (
    <div className="rounded-lg border border-line bg-sidebar p-2 focus-within:border-primary/60 focus-within:ring-2 focus-within:ring-primary/20">
      <div className="flex flex-wrap gap-1.5">
        {value.map((s) => <SkillChip key={s} name={s} tone="have" onRemove={() => onChange(value.filter((x) => x !== s))} />)}
        <div className="relative min-w-[180px] flex-1">
          <input value={q} onChange={(e) => setQ(e.target.value)} onFocus={() => setFocus(true)} onBlur={() => setTimeout(() => setFocus(false), 150)}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(options[0]?.name ?? q); }
              if (e.key === "Backspace" && !q && value.length) onChange(value.slice(0, -1));
            }}
            placeholder={value.length ? "" : placeholder} className="h-7 w-full bg-transparent px-1 text-[13px] text-ink outline-none placeholder:text-faint" aria-label="Add skill" />
          {focus && q && options.length > 0 && (
            <div className="absolute z-30 mt-1 w-64 overflow-hidden rounded-lg border border-line-2 bg-card shadow-2xl">
              {options.map((o) => (
                <button key={o.name} onMouseDown={() => add(o.name)} className="flex w-full items-center justify-between px-3 py-1.5 text-left text-[13px] hover:bg-white/5">
                  <span className="flex items-center gap-1.5"><Plus size={12} className="text-faint" />{o.name}</span><span className="text-[11px] text-faint">{o.category}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
