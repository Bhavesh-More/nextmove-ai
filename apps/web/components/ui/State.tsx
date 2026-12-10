import type { ReactNode } from "react";
import { ApiError } from "@/lib/api";
import { Button } from "./Button";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-3 py-10 text-caption text-forest-ink/80">
      <span className="size-3 animate-pulse rounded-full bg-forest-ink" aria-hidden="true" />
      {label}…
    </div>
  );
}

export function Skeleton({ className = "h-24" }: { className?: string }) {
  return <div aria-hidden="true" className={`skeleton rounded-cards ${className}`} />;
}

/** Placeholder that mirrors the real layout so content does not jump when it arrives. */
export function ListSkeleton({ rows = 4, label = "Loading" }: { rows?: number; label?: string }) {
  return (
    <div role="status" aria-label={label} className="flex flex-col gap-3">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex items-center gap-4 rounded-cards border border-pencil-gray/60 p-4">
          <Skeleton className="size-11 rounded-[10px]" />
          <div className="flex flex-1 flex-col gap-2"><Skeleton className="h-4 w-2/5 rounded-md" /><Skeleton className="h-3 w-3/5 rounded-md" /></div>
          <Skeleton className="size-12 rounded-full" />
        </div>
      ))}
      <span className="sr-only">{label}…</span>
    </div>
  );
}

export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="rounded-cards border border-dashed border-pencil-gray p-10 text-center">
      <p className="text-body font-semibold">{title}</p>
      {hint && <p className="mx-auto mt-2 max-w-md text-body-sm">{hint}</p>}
      {action && <div className="mt-5 flex justify-center">{action}</div>}
    </div>
  );
}

/** API errors carry safe, user-facing messages; anything else gets a generic line (no internals). */
export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  const message = error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
  return (
    <div role="alert" className="rounded-cards border border-terracotta bg-cream-paper p-6">
      <p className="font-semibold text-terracotta">We couldn&apos;t load this</p>
      <p className="mt-1 text-body-sm">{message}</p>
      {onRetry && (
        <div className="mt-4">
          <Button variant="outline" onClick={onRetry}>
            Try again
          </Button>
        </div>
      )}
    </div>
  );
}
