import type { ReactNode } from "react";
import { cn } from "./cn";

type Tone = "plain" | "mint" | "teal" | "blush" | "yellow" | "terracotta";
const tones: Record<Tone, string> = {
  plain: "bg-whisper-gray text-forest-ink",
  mint: "bg-sticky-note-mint",
  teal: "bg-sticky-note-teal",
  blush: "bg-sticky-note-blush",
  yellow: "bg-highlighter-yellow",
  terracotta: "bg-terracotta text-cream-paper",
};

export function Tag({ tone = "plain", children, mono }: { tone?: Tone; children: ReactNode; mono?: boolean }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-[13px] leading-5", mono && "font-mono text-[12px]", tones[tone])}>
      {children}
    </span>
  );
}
