"use client";

import { ArrowUp, ClipboardCheck, History, Search, SlidersHorizontal, Sparkles, Wrench } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Chip } from "@/components/ui/Chip";
import { ErrorState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { agentApi } from "@/services";
import { HistoryPanel } from "./HistoryPanel";
import { Markdown } from "./Markdown";
import { extractResults, JobResultCard, ReviewResultCard, type ToolCall } from "./ToolResults";

interface Msg { id: string; role: "user" | "assistant"; content: string; tools?: ToolCall[] }

const STARTERS = [
  [Search, "Find me jobs", "Which jobs match me best?"],
  [ClipboardCheck, "Review my resume", "Review my resume for my top matching job"],
  [SlidersHorizontal, "Set a preference", "I only want remote jobs"],
  [Sparkles, "Plan my skills", "What am I missing for my top match?"],
] as const;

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

function AssistantMessage({ m, onAsk, last }: { m: Msg; onAsk: (t: string) => void; last: boolean }) {
  const { jobs, review } = extractResults(m.tools);
  const top = jobs[0]?.brief;
  return (
    <div className="flex animate-rise gap-3">
      <span className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-full bg-sticky-note-mint"><Sparkles aria-hidden="true" className="size-3.5" /></span>
      <div className="min-w-0 flex-1">
        <Markdown>{m.content}</Markdown>
        {review && <div className="mt-3"><ReviewResultCard r={review} /></div>}
        {jobs.length > 0 && (
          <ul aria-label="Jobs found" className="mt-3 flex flex-col gap-2">{jobs.map((j) => <JobResultCard key={j.brief.id} r={j} />)}</ul>
        )}
        {m.tools && <ToolTrace tools={m.tools} />}
        {last && top && (
          <div className="mt-3 flex flex-wrap gap-2">
            <Link href={`/app/jobs/${top.id}/review`} className="press inline-flex min-h-9 items-center rounded-full border border-forest-ink/35 px-3.5 text-caption font-medium hover:bg-forest-ink/[0.04]">Review my resume for the top job</Link>
            <Chip pressed={false} onClick={() => onAsk("Save the top one")}>Save the top one</Chip>
            <Chip pressed={false} onClick={() => onAsk("Which of these should I apply to first, and why?")}>Which first?</Chip>
          </div>
        )}
      </div>
    </div>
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
    field.current?.focus();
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
  const history = <HistoryPanel threads={threads.data?.items} activeId={active} onOpen={open} onNew={fresh} />;
  const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant")?.id;

  return (
    <div className="flex h-full">
      {/* Second sidebar: conversation history */}
      <aside aria-label="Conversations" className="hidden w-[272px] shrink-0 border-r border-forest-ink/10 bg-whisper-gray/50 lg:block">
        {history}
      </aside>
      {historyOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button type="button" aria-label="Close history" className="absolute inset-0 bg-forest-ink/30" onClick={() => setHistoryOpen(false)} />
          <aside aria-label="Conversations" className="absolute inset-y-0 left-0 w-[290px] animate-fade bg-cream-paper shadow-subtle-2">{history}</aside>
        </div>
      )}

      <section aria-label="Conversation" className="relative flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 shrink-0 items-center gap-2 border-b border-forest-ink/10 px-4 lg:hidden">
          <button type="button" aria-label="Show conversation history" aria-expanded={historyOpen} onClick={() => setHistoryOpen(true)} className="press -ml-1.5 grid size-9 place-items-center rounded-buttons hover:bg-forest-ink/[0.06]">
            <History aria-hidden="true" className="size-[18px]" />
          </button>
          <p className="font-semibold">Career agent</p>
        </header>

        <div className="flex-1 overflow-y-auto" aria-live="polite">
          <div className="mx-auto flex min-h-full w-full max-w-[760px] flex-col gap-7 px-4 py-8 sm:px-6">
            {empty && (
              <div className="m-auto flex w-full animate-rise flex-col items-center py-6 text-center">
                <span className="grid size-12 place-items-center rounded-full bg-highlighter-yellow"><Sparkles aria-hidden="true" className="size-5" /></span>
                <h1 className="mt-5 font-display text-[34px] leading-[1.08] tracking-[0.04em] sm:text-[40px]">Career agent</h1>
                <h2 className="mt-3 max-w-md text-body text-forest-ink/80">Ask me to find jobs, review your resume against a posting, or remember what you want.</h2>
                <p className="mt-1 text-caption text-forest-ink/60">Every tool I use is shown. Nothing is saved unless you ask.</p>
                <div className="mt-8 grid w-full max-w-xl gap-3 sm:grid-cols-2">
                  {STARTERS.map(([Icon, title, prompt]) => (
                    <button key={title} type="button" onClick={() => void send(prompt)} className="press flex items-start gap-3 rounded-cards border border-forest-ink/15 p-4 text-left hover:border-forest-ink/40 hover:bg-forest-ink/[0.02]">
                      <span className="grid size-8 shrink-0 place-items-center rounded-full bg-sticky-note-mint"><Icon aria-hidden="true" className="size-4" /></span>
                      <span><span className="block text-caption font-semibold">{title}</span><span className="mt-0.5 block text-[12px] text-forest-ink/65">{prompt}</span></span>
                    </button>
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
                <AssistantMessage key={m.id} m={m} last={m.id === lastAssistant} onAsk={(t) => void send(t)} />
              ),
            )}
            {sending && (
              <p role="status" className="flex items-center gap-2.5 self-start text-caption text-forest-ink/70">
                <span className="flex gap-1" aria-hidden="true">{[0, 1, 2].map((i) => <span key={i} className="size-1.5 animate-pulse rounded-full bg-forest-ink/60" style={{ animationDelay: `${i * 150}ms` }} />)}</span>
                Working on it…
              </p>
            )}
            {threads.error && <ErrorState error={threads.error} onRetry={threads.refetch} />}
            {error && <p role="alert" className="rounded-cards border border-terracotta p-3 text-body-sm text-terracotta">{error}</p>}
            <div ref={end} />
          </div>
        </div>

        <div className="shrink-0 px-4 pb-4 pt-2 sm:px-6">
          <form
            className="mx-auto flex w-full max-w-[760px] items-end gap-2 rounded-[22px] border border-forest-ink/25 bg-cream-paper p-2 shadow-subtle-2 focus-within:border-forest-ink"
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
            <button type="submit" aria-label="Send" disabled={sending || !input.trim()} className="press grid size-10 shrink-0 place-items-center rounded-full bg-forest-ink text-cream-paper disabled:bg-forest-ink/25">
              <ArrowUp aria-hidden="true" className="size-[18px]" />
            </button>
          </form>
          <p className="mt-2 hidden text-center text-[11px] text-forest-ink/50 sm:block">Enter to send · Shift+Enter for a new line · Scores come from a fixed formula, not the model</p>
        </div>
      </section>
    </div>
  );
}
