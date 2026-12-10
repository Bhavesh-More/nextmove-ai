import type { ReactNode } from "react";
import { cn } from "./cn";

/** Toggle chip: pressed state is the whole affordance (no checkbox chrome). */
export function Chip({ pressed, onClick, children, icon }: { pressed: boolean; onClick: () => void; children: ReactNode; icon?: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cn(
        "press inline-flex min-h-9 items-center gap-1.5 rounded-full border px-3.5 text-caption font-medium",
        pressed ? "border-forest-ink bg-forest-ink text-cream-paper" : "border-pencil-gray bg-cream-paper hover:border-forest-ink",
      )}
    >
      {icon}
      {children}
    </button>
  );
}

/** Single-choice segmented control (e.g. sort order). */
export function Segmented<T extends string>({ label, value, onChange, options }: { label: string; value: T; onChange: (v: T) => void; options: [T, string][] }) {
  return (
    <div role="group" aria-label={label} className="inline-flex rounded-full bg-whisper-gray p-0.5">
      {options.map(([v, text]) => (
        <button
          key={v}
          type="button"
          aria-pressed={value === v}
          onClick={() => onChange(v)}
          className={cn("press min-h-8 rounded-full px-3.5 text-caption font-medium", value === v ? "bg-cream-paper shadow-subtle" : "text-forest-ink/70 hover:text-forest-ink")}
        >
          {text}
        </button>
      ))}
    </div>
  );
}
