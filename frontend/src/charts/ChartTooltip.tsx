import type { ReactNode } from "react";

/** Shared tooltip shell: values in text inks; a colour swatch carries series identity. */
export function TooltipBox({ title, rows, footer }: { title?: ReactNode; rows: { color?: string; label: ReactNode; value: ReactNode }[]; footer?: ReactNode }) {
  return (
    <div className="min-w-[160px] rounded-lg border border-line-2 bg-[#0f1626]/95 px-3 py-2.5 shadow-2xl backdrop-blur">
      {title && <div className="mb-1.5 text-[11.5px] font-medium text-muted">{title}</div>}
      <div className="space-y-1">
        {rows.map((r, i) => (
          <div key={i} className="flex items-center justify-between gap-5 text-[12.5px]">
            <span className="flex items-center gap-1.5 text-[#cbd5e1]">
              {r.color && <span className="h-2 w-2 rounded-[3px]" style={{ background: r.color }} />}
              {r.label}
            </span>
            <span className="num font-medium text-ink">{r.value}</span>
          </div>
        ))}
      </div>
      {footer && <div className="mt-2 border-t border-line pt-1.5 text-[11px] text-faint">{footer}</div>}
    </div>
  );
}
