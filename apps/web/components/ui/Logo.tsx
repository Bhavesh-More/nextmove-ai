import Link from "next/link";

/** 40x40 highlighter-yellow square + wordmark (Inter 700, 20px). The hand-drawn monogram is approximated with type. */
export function Logo({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className="flex items-center gap-2">
      <span aria-hidden="true" className="grid size-10 place-items-center rounded-[6px] bg-highlighter-yellow font-display text-[20px] leading-none">
        nm
      </span>
      <span className="text-[20px] font-bold">NextMove AI</span>
    </Link>
  );
}
