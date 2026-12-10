import { cn } from "./cn";

export function ScoreBar({ label, value, emphasis }: { label: string; value: number; emphasis?: boolean }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <div className="flex items-center gap-3">
      <span className={cn("w-28 shrink-0 text-caption", emphasis ? "font-semibold" : "text-forest-ink/80")}>{label}</span>
      <div role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={v} className="h-1.5 flex-1 overflow-hidden rounded-full bg-forest-ink/10">
        <div className="h-full rounded-full bg-forest-ink" style={{ width: `${v}%`, transition: "width 700ms var(--ease-spring)" }} />
      </div>
      <span className="tnum w-7 text-right text-[13px] font-medium">{v}</span>
    </div>
  );
}
