import type { ReactNode } from "react";

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-8 flex animate-rise flex-wrap items-end justify-between gap-4 sm:mb-10">
      <div className="min-w-0">
        <h1 className="font-display text-[34px] leading-[1.05] tracking-[0.04em] sm:text-[40px]">{title}</h1>
        {subtitle && <p className="mt-3 max-w-xl text-body-sm text-forest-ink/75">{subtitle}</p>}
      </div>
      {actions}
    </div>
  );
}
