import { cn } from "./cn";

/** Circular score: one glanceable number instead of a bar repeated down a list. role=meter for assistive tech. */
export function MatchRing({ value, size = 48, label = "Match score", className }: { value: number; size?: number; label?: string; className?: string }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  const stroke = size >= 72 ? 6 : 4;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={v}
      className={cn("relative shrink-0", className)}
      style={{ width: size, height: size }}
    >
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-pencil-gray)" strokeOpacity="0.45" strokeWidth={stroke} />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--color-forest-ink)" strokeWidth={stroke}
          strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)}
          style={{ transition: "stroke-dashoffset 700ms var(--ease-spring)" }}
        />
      </svg>
      <span className={cn("tnum absolute inset-0 grid place-items-center font-semibold", size >= 72 ? "text-[24px]" : "text-[14px]")} aria-hidden="true">
        {v}
      </span>
    </div>
  );
}
