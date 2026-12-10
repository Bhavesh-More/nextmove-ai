import { cn } from "./cn";

export function ScoreBar({ label, value, emphasis }: { label: string; value: number; emphasis?: boolean }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className="flex items-center gap-3">
      <span className={cn("w-36 shrink-0 text-caption", emphasis && "font-semibold")}>{label}</span>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={v}
        className="h-2 flex-1 overflow-hidden rounded-full border border-forest-ink/40"
      >
        <div className="h-full bg-forest-ink" style={{ width: `${v}%` }} />
      </div>
      <span className="w-8 text-right font-mono text-[12px]">{v}</span>
    </div>
  );
}
