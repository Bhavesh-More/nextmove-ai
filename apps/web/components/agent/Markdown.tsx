import type { ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Assistant text may quote third-party content, so raw HTML is never rendered: only markdown structure. */
export function Markdown({ children }: { children: string }) {
  return (
    <div className="flex flex-col gap-3 text-body-sm leading-relaxed [&>*:first-child]:mt-0">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => <p>{children}</p>,
          strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
          ul: ({ children }) => <ul className="flex list-disc flex-col gap-1 pl-5 marker:text-forest-ink/50">{children}</ul>,
          ol: ({ children }) => <ol className="flex list-decimal flex-col gap-1 pl-5 marker:text-forest-ink/60">{children}</ol>,
          h1: ({ children }) => <h3 className="text-body font-semibold">{children}</h3>,
          h2: ({ children }) => <h3 className="text-body font-semibold">{children}</h3>,
          h3: ({ children }) => <h4 className="font-semibold">{children}</h4>,
          code: ({ children }) => <code className="rounded bg-whisper-gray px-1.5 py-0.5 font-mono text-[12px]">{children}</code>,
          a: ({ href, children }: { href?: string; children?: ReactNode }) => (
            <a href={href} target="_blank" rel="noopener noreferrer nofollow" className="underline underline-offset-4">{children}</a>
          ),
          table: ({ children }) => <div className="overflow-x-auto rounded-cards border border-forest-ink/15"><table className="w-full text-left text-caption">{children}</table></div>,
          th: ({ children }) => <th className="border-b border-forest-ink/15 bg-whisper-gray px-3 py-2 font-semibold">{children}</th>,
          td: ({ children }) => <td className="border-b border-forest-ink/10 px-3 py-2 align-top">{children}</td>,
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
