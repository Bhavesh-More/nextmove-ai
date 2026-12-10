import type { ReactNode } from "react";

/** Marker-pen wash behind a word in a display headline. */
export function Highlight({ children }: { children: ReactNode }) {
  return <span className="bg-highlighter-yellow px-2">{children}</span>;
}
