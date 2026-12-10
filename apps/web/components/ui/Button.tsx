import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

type Variant = "primary" | "outline" | "pastel" | "ghost";
type Tone = "mint" | "teal" | "blush";
type Size = "lg" | "md" | "sm";

interface Props extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "className"> {
  variant?: Variant;
  tone?: Tone;
  size?: Size;
  arrow?: boolean;
  loading?: boolean;
  href?: string;
  full?: boolean;
  children: ReactNode;
}

const base =
  "press inline-flex items-center justify-center gap-2 rounded-buttons font-medium select-none " +
  "disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100";
const variants: Record<Variant, string> = {
  primary: "bg-forest-ink text-cream-paper shadow-subtle hover:bg-[#25460a]",
  outline: "border border-forest-ink/70 bg-transparent text-forest-ink hover:border-forest-ink hover:bg-forest-ink/[0.04]",
  pastel: "text-forest-ink hover:brightness-[0.97]",
  ghost: "text-forest-ink hover:bg-forest-ink/[0.06]",
};
const tones: Record<Tone, string> = { mint: "bg-sticky-note-mint", teal: "bg-sticky-note-teal", blush: "bg-sticky-note-blush" };
// DESIGN.md: hero CTA 19px 40px; compact 12px 20px; nav/outline 8px 16px. In-app default is compact.
const sizes: Record<Size, string> = { lg: "px-10 py-[19px] text-body-sm", md: "px-5 py-3 text-body-sm", sm: "px-4 py-2 text-caption" };

export function Button({ variant = "primary", tone = "mint", size = "md", arrow, loading, href, full, children, ...rest }: Props) {
  const cls = cn(base, variants[variant], variant === "pastel" && tones[tone], sizes[size], full && "w-full");
  const content = (
    <>
      {loading && <span aria-hidden="true" className="size-4 animate-spin rounded-full border-2 border-current border-t-transparent" />}
      {arrow && !loading && <span aria-hidden="true">→</span>}
      {children}
    </>
  );
  if (href && !rest.disabled) {
    return (
      <Link href={href} className={cls}>
        {content}
      </Link>
    );
  }
  return (
    <button {...rest} type={rest.type ?? "button"} disabled={rest.disabled || loading} aria-busy={loading || undefined} className={cls}>
      {content}
    </button>
  );
}
