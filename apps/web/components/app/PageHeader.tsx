import type { ReactNode } from "react";

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="font-display text-[40px] leading-[1.1] tracking-[0.04em]">{title}</h1>
        {subtitle && <p className="mt-2 max-w-2xl text-body-sm">{subtitle}</p>}
      </div>
      {actions}
    </div>
  );
}
