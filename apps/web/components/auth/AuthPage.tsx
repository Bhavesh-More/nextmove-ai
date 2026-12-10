import type { ReactNode } from "react";
import { Logo } from "@/components/ui/Logo";

export function AuthPage({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="mx-auto w-full max-w-md px-4 py-10">
      <Logo />
      <h1 className="mt-10 font-display text-heading-sm leading-[1.1] tracking-[0.04em]">{title}</h1>
      <p className="mt-2 mb-8 text-body-sm">{subtitle}</p>
      {children}
    </div>
  );
}
