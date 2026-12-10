"use client";

import { ArrowUp, History, Plus, Sparkles, Wrench } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Chip } from "@/components/ui/Chip";
import { ErrorState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { agentApi } from "@/services";

interface ToolCall { tool: string; ok: boolean; error?: { code?: string; message?: string } | null }
interface Msg { id: string; role: "user" | "assistant"; content: string; tools?: ToolCall[] }

const SUGGESTIONS = [
  "Which jobs match me best?",
  "Find roles where I build mobile apps",
  "I only want remote jobs",
  "What am I missing for my top match?",
];

function ToolTrace({ tools }: { tools: ToolCall[] }) {
  if (!tools.length) return null;
  const failed = tools.some((t) => !t.ok);
  return (
    <details className="group mt-3" open={failed}>
      <summary className="press inline-flex cursor-pointer list-none items-center gap-1.5 rounded-full bg-whisper-gray px-2.5 py-1 text-[12px] text-forest-ink/75 [&::-webkit-details-marker]:hidden">
        <Wrench aria-hidden="true" className="size-3" />
        Used {tools.length} {tools.length === 1 ? "tool" : "tools"}{failed ? " · 1 failed" : ""}
      </summary>
      <ul aria-label="Tool calls" className="mt-2 flex flex-wrap gap-1.5">
        {tools.map((t, i) => (
          <li key={i} className={`rounded-full px-2.5 py-0.5 font-mono text-[12px] ${t.ok ? "bg-sticky-note-mint" : "bg-terracotta text-cream-paper"}`}>
            {t.tool} {t.ok ? "✓" : `— failed (${t.error?.code ?? "error"})`}
          </li>
        ))}
      </ul>
    </details>
  );
}

export function AgentChat() {
  const threads = useQuery(() => agentApi.threads(), []);
  const [active, setActive] = useState<string | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);

  useEffect(() => { end.current?.scrollIntoView?.({ behavior: "smooth", block: "end" }); }, [messages.length, sending]);
  useEffect(() => {
    const el = field.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  async function open(id: string) {
    setError(null);
    setHistoryOpen(false);
    try {
      const t = await agentApi.get(id);
      setActive(id);
      setMessages(t.messages.map((m) => ({ id: m.id, role: m.role as Msg["role"], content: m.content, tools: m.tool_calls as unknown as ToolCall[] })));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not open the conversation");
    }
  }

  function fresh() {
    setActive(null);
    setMessages([]);
    setError(null);
    setHistoryOpen(false);
  }

  async function send(text?: string) {
    const content = (text ?? input).trim();
    if (!content || sending) return;
    setSending(true);
    setError(null);
    setInput("");
    setMessages((m) => [...m, { id: `local-${m.length}`, role: "user", content }]);
    try {
      let threadId = active;
      if (!threadId) {
        threadId = (await agentApi.create()).id;
        setActive(threadId);
      }
      const turn = await agentApi.send(threadId, content);
      setMessages((m) => [...m, { id: turn.message_id, role: "assistant", content: turn.reply, tools: turn.tool_calls as unknown as ToolCall[] }]);
      void threads.refetch();
    } catch (e) {
      setError(e instanceof Error ? e.message : "The assistant could not answer");
      setInput((cur) => cur || content); // let the user retry without retyping
    } finally {
      setSending(false);
    }
  }

  const empty = messages.length === 0 && !sending;
  const list = (
    <ul className="flex flex-col gap-0.5">
      {threads.data?.items.map((t) => (
        <li key={t.id}>
          <button
            type="button"
            onClick={() => open(t.id)}
            aria-current={active === t.id ? "true" : undefined}
            className={`press w-full truncate rounded-buttons px-3 py-2 text-left text-caption ${active === t.id ? "bg-sticky-note-mint font-medium" : "hover:bg-forest-ink/[0.05]"}`}
          >
            {t.title}
          </button>
        </li>
      ))}
      {threads.data && threads.data.items.length === 0 && <li className="px-3 py-2 text-caption text-forest-ink/60">No conversations yet</li>}
    </ul>
  );

  return (
    <div className="grid gap-8 lg:grid-cols-[240px_minmax(0,1fr)]">
      <aside aria-label="Conversations" className="flex flex-col gap-3 lg:sticky lg:top-24 lg:self-start">
        <div className="flex items-center gap-2">
          <button type="button" onClick={fresh} className="press inline-flex min-h-10 flex-1 items-center justify-center gap-2 rounded-buttons border border-forest-ink/70 px-3 text-caption font-medium hover:bg-forest-ink/[0.04]">
            <Plus aria-hidden="true" className="size-4" /> New conversation
          </button>
          <button type="button" aria-label="Show conversation history" aria-expanded={historyOpen} onClick={() => setHistoryOpen((o) => !o)} className="press grid size-10 place-items-center rounded-buttons border border-forest-ink/20 lg:hidden">
            <History aria-hidden="true" className="size-4" />
          </button>
        </div>
        {threads.error && <ErrorState error={threads.error} onRetry={threads.refetch} />}
        <div className={`${historyOpen ? "block" : "hidden"} lg:block`}>{list}</div>
      </aside>

      <section aria-label="Conversation" className="flex min-h-[62dvh] min-w-0 flex-col">
        <div className="flex flex-1 flex-col gap-6" aria-live="polite">
          {empty && (
            <div className="m-auto flex max-w-xl animate-rise flex-col items-center py-10 text-center">
              <span className="grid size-12 place-items-center rounded-full bg-highlighter-yellow"><Sparkles aria-hidden="true" className="size-5" /></span>
              <h2 className="mt-5 text-[22px] font-semibold">Ask me to find jobs, explain a match, or remember what you want.</h2>
              <p className="mt-2 text-body-sm text-forest-ink/70">Every tool I use is shown, and nothing is saved unless you ask.</p>
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <Chip key={s} pressed={false} onClick={() => void send(s)}>{s}</Chip>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) =>
            m.role === "user" ? (
              <div key={m.id} className="animate-rise self-end rounded-[20px] rounded-br-md bg-forest-ink px-4 py-2.5 text-body-sm text-cream-paper sm:max-w-[80%]">
                <p className="whitespace-pre-wrap">{m.content}</p>
              </div>
            ) : (
              <div key={m.id} className="flex animate-rise gap-3 self-start sm:max-w-[88%]">
                <span className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full bg-sticky-note-mint"><Sparkles aria-hidden="true" className="size-3.5" /></span>
                <div className="min-w-0">
                  <p className="whitespace-pre-wrap text-body-sm leading-relaxed">{m.content}</p>
                  {m.tools && <ToolTrace tools={m.tools} />}
                </div>
              </div>
            ),
          )}
          {sending && (
            <p role="status" className="flex items-center gap-2.5 self-start text-caption text-forest-ink/70">
              <span className="flex gap-1" aria-hidden="true">{[0, 1, 2].map((i) => <span key={i} className="size-1.5 animate-pulse rounded-full bg-forest-ink/60" style={{ animationDelay: `${i * 150}ms` }} />)}</span>
              Working on it…
            </p>
          )}
          {error && <p role="alert" className="rounded-cards border border-terracotta p-3 text-body-sm text-terracotta">{error}</p>}
          <div ref={end} />
        </div>

        <form
          className="glass sticky bottom-[84px] z-10 mt-6 flex items-end gap-2 rounded-[22px] border border-forest-ink/20 p-2 shadow-subtle-2 md:bottom-4"
          onSubmit={(e) => { e.preventDefault(); void send(); }}
        >
          <textarea
            ref={field}
            aria-label="Message"
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(); } }}
            maxLength={4000}
            placeholder="Message the career agent…"
            className="max-h-40 min-h-10 flex-1 resize-none bg-transparent px-3 py-2 text-body-sm placeholder:text-forest-ink/45 focus:outline-none"
          />
          <button
            type="submit"
            aria-label="Send"
            disabled={sending || !input.trim()}
            className="press grid size-10 shrink-0 place-items-center rounded-full bg-forest-ink text-cream-paper disabled:bg-forest-ink/25"
          >
            <ArrowUp aria-hidden="true" className="size-[18px]" />
          </button>
        </form>
      </section>
    </div>
  );
}
