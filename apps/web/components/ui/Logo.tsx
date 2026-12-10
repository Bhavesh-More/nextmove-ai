import Link from "next/link";

/** Yellow tile + wordmark. The hand-drawn monogram from DESIGN.md is approximated with the display face. */
export function Logo({ href = "/", compact = false }: { href?: string; compact?: boolean }) {
  return (
    <Link href={href} className="press flex items-center gap-2.5" aria-label="NextMove AI home">
      <span aria-hidden="true" className="grid size-9 place-items-center rounded-[8px] bg-highlighter-yellow font-display text-[16px] leading-none tracking-[0.02em]">
        nm
      </span>
      {!compact && <span className="text-[18px] font-bold tracking-[-0.01em]">NextMove AI</span>}
    </Link>
  );
}
