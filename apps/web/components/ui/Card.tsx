import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

export type CardTone = "plain" | "mint" | "teal" | "blush" | "yellow";
const tones: Record<CardTone, string> = {
  plain: "bg-cream-paper border border-forest-ink/80",
  mint: "bg-sticky-note-mint",
  teal: "bg-sticky-note-teal",
  blush: "bg-sticky-note-blush",
  yellow: "bg-highlighter-yellow",
};

/** Sticky-note card: colour fill does the separation, no shadow (DESIGN.md). */
export function Card({ tone = "plain", className, children, ...rest }: { tone?: CardTone; children: ReactNode } & Omit<HTMLAttributes<HTMLDivElement>, "className"> & { className?: string }) {
  return (
    <div {...rest} className={cn("rounded-cards p-6", tones[tone], className)}>
      {children}
    </div>
  );
}
