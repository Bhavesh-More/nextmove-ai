import { cn } from "./cn";

const TONES = ["bg-sticky-note-mint", "bg-sticky-note-teal", "bg-sticky-note-blush", "bg-highlighter-yellow"];

function hash(s: string) {
  let h = 0;
  for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h;
}

/** Company initials on a stable pastel tile: gives every row an anchor without needing logos. */
export function Monogram({ name, size = 44, className }: { name: string; size?: number; className?: string }) {
  const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]!.toUpperCase()).join("");
  return (
    <span
      aria-hidden="true"
      className={cn("grid shrink-0 place-items-center rounded-[10px] font-semibold", TONES[hash(name) % TONES.length], className)}
      style={{ width: size, height: size, fontSize: size * 0.36 }}
    >
      {initials}
    </span>
  );
}
