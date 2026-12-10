import { Fragment } from "react";

const HEADING = /^(about( us| the (role|job|team|company))?|responsibilities|requirements?|qualifications?|nice to have|preferred( qualifications| skills)?|benefits|perks|what you('|’)ll (do|need)|what we offer|must have|bonus( points)?|good to have)\s*:?$/i;
const BANNER = /^\[DEMONSTRATION LISTING[^\]]*\]\s*$/i;

type Block = { kind: "h"; text: string } | { kind: "p"; text: string } | { kind: "ul"; items: string[] };

export function parseDescription(raw: string): { banner: string | null; blocks: Block[] } {
  const blocks: Block[] = [];
  let banner: string | null = null;
  for (const line of raw.split("\n").map((l) => l.trim()).filter(Boolean)) {
    if (BANNER.test(line)) { banner = line.replace(/^\[|\]$/g, ""); continue; }
    if (HEADING.test(line)) { blocks.push({ kind: "h", text: line.replace(/:$/, "") }); continue; }
    const bullet = line.match(/^[-•*]\s+(.*)$/);
    if (bullet) {
      const last = blocks[blocks.length - 1];
      if (last?.kind === "ul") last.items.push(bullet[1]);
      else blocks.push({ kind: "ul", items: [bullet[1]] });
      continue;
    }
    blocks.push({ kind: "p", text: line });
  }
  return { banner, blocks };
}

/** Third-party text is structured for reading but only ever rendered as text nodes (never HTML). */
export function FormattedDescription({ text }: { text: string }) {
  const { banner, blocks } = parseDescription(text);
  return (
    <div className="max-w-[640px]">
      {banner && <p className="mb-4 rounded-buttons bg-highlighter-yellow/60 px-3 py-2 text-caption">{banner}</p>}
      {blocks.map((b, i) => (
        <Fragment key={i}>
          {b.kind === "h" && <h3 className="mb-2 mt-6 text-body-sm font-semibold first:mt-0">{b.text}</h3>}
          {b.kind === "p" && <p className="mb-3 text-body-sm leading-relaxed text-forest-ink/90">{b.text}</p>}
          {b.kind === "ul" && (
            <ul className="mb-3 flex flex-col gap-1.5">
              {b.items.map((it, j) => (
                <li key={j} className="relative pl-5 text-body-sm leading-relaxed text-forest-ink/90 before:absolute before:left-1 before:top-[0.7em] before:size-1.5 before:rounded-full before:bg-forest-ink/50">{it}</li>
              ))}
            </ul>
          )}
        </Fragment>
      ))}
    </div>
  );
}
