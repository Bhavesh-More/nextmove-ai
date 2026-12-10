import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

type Variant = "primary" | "outline" | "pastel";
type Tone = "mint" | "teal" | "blush";

interface Props extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "className"> {
  variant?: Variant;
  tone?: Tone;
  size?: "md" | "sm";
  arrow?: boolean;
  loading?: boolean;
  href?: string;
  children: ReactNode;
}

const base =
  "inline-flex items-center justify-center gap-2 rounded-buttons font-medium transition-[box-shadow,opacity] " +
  "disabled:opacity-50 disabled:cursor-not-allowed hover:shadow-subtle-2";
const variants: Record<Variant, string> = {
  primary: "bg-forest-ink text-cream-paper shadow-subtle",
  outline: "border border-forest-ink bg-transparent text-forest-ink",
  pastel: "text-forest-ink",
};
const tones: Record<Tone, string> = { mint: "bg-sticky-note-mint", teal: "bg-sticky-note-teal", blush: "bg-sticky-note-blush" };
const sizes = { md: "px-10 py-[19px] text-body-sm", sm: "px-4 py-2 text-caption" };

export function Button({ variant = "primary", tone = "mint", size, arrow, loading, href, children, ...rest }: Props) {
  // Primary CTAs are chunky by default; outline/pastel buttons use the compact size (DESIGN.md).
  const resolved = size ?? (variant === "primary" ? "md" : "sm");
  const cls = cn(base, variants[variant], variant === "pastel" && tones[tone], sizes[resolved]);
  const content = (
    <>
      {arrow && <span aria-hidden="true">→</span>}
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
