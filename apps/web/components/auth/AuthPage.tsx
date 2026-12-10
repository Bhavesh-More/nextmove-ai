import { Check } from "lucide-react";
import type { ReactNode } from "react";
import { Logo } from "@/components/ui/Logo";

const POINTS = ["Upload a resume and review what we extracted", "Match scores with the evidence behind them", "An agent that shows every tool it uses"];

export function AuthPage({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <aside className="hidden flex-col justify-between bg-sticky-note-mint p-12 lg:flex">
        <Logo />
        <div>
          <p className="font-display text-[56px] leading-[1.02] tracking-[0.04em]">Find the job that fits.</p>
          <ul className="mt-10 flex flex-col gap-4">
            {POINTS.map((p) => (
              <li key={p} className="flex items-start gap-3 text-body-sm">
                <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-forest-ink text-cream-paper"><Check aria-hidden="true" className="size-3" /></span>
                {p}
              </li>
            ))}
          </ul>
        </div>
        <p className="text-caption text-forest-ink/70">Listings in this build are fictional demonstration data.</p>
      </aside>
      <main className="flex items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-[420px] animate-rise">
          <div className="lg:hidden"><Logo /></div>
          <h1 className="mt-10 font-display text-[36px] leading-[1.08] tracking-[0.04em] lg:mt-0 sm:text-[40px]">{title}</h1>
          <p className="mb-8 mt-3 text-body-sm text-forest-ink/75">{subtitle}</p>
          {children}
        </div>
      </main>
    </div>
  );
}
