export function LogoMark({ size = 26 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <rect width="32" height="32" rx="9" fill="#121A2B" stroke="rgb(148 163 184 / 0.18)" />
      <g stroke="#8B5CF6" strokeWidth="1.8" strokeLinecap="round" opacity="0.9">
        <line x1="9.5" y1="21.5" x2="16" y2="9.5" />
        <line x1="16" y1="9.5" x2="22.5" y2="19.5" />
        <line x1="9.5" y1="21.5" x2="22.5" y2="19.5" />
      </g>
      <circle cx="16" cy="9.5" r="3" fill="#22D3EE" />
      <circle cx="9.5" cy="21.5" r="3" fill="#8B5CF6" />
      <circle cx="22.5" cy="19.5" r="3" fill="#A3E635" />
    </svg>
  );
}

export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <LogoMark />
      <span className="font-display text-[16px] font-semibold tracking-tight text-ink">SkillGraph</span>
    </span>
  );
}
