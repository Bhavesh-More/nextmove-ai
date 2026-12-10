"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { agentApi } from "@/services";

interface ToolCall { tool: string; ok: boolean; error?: { code?: string; message?: string } | null }
interface Msg { id: string; role: "user" | "assistant"; content: string; tools?: ToolCall[] }

function ToolTrace({ tools }: { tools: ToolCall[] }) {
  if (!tools.length) return null;
  return (
    <ul aria-label="Tool calls" className="mt-2 flex flex-wrap gap-2">
      {tools.map((t, i) => (
        <li key={i} className={`rounded-full px-3 py-0.5 font-mono text-[12px] ${t.ok ? "bg-sticky-note-mint" : "bg-terracotta text-cream-paper"}`}>
          {t.tool} {t.ok ? "✓" : `— failed (${t.error?.code ?? "error"})`}
        </li>
      ))}
    </ul>
  );
}

export function AgentChat() {
  const threads = useQuery(() => agentApi.threads(), []);
  const [active, setActive] = useState<string | null>(null);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function open(id: string) {
    setError(null);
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
  }

  async function send() {
    const content = input.trim();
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

  return (
    <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
      <aside aria-label="Conversations" className="flex flex-col gap-3">
        <Button variant="outline" onClick={fresh}>New conversation</Button>
        {threads.error && <ErrorState error={threads.error} onRetry={threads.refetch} />}
        <ul className="flex flex-col gap-1">
          {threads.data?.items.map((t) => (
            <li key={t.id}>
              <button
                type="button"
                onClick={() => open(t.id)}
                aria-current={active === t.id ? "true" : undefined}
                className={`w-full rounded-buttons px-3 py-2 text-left text-caption ${active === t.id ? "bg-sticky-note-mint" : "hover:bg-whisper-gray"}`}
              >
                {t.title}
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <section aria-label="Conversation" className="flex min-h-[60vh] flex-col rounded-cards border border-forest-ink/80">
        <div className="flex flex-1 flex-col gap-4 p-5" aria-live="polite">
          {messages.length === 0 && (
            <div className="m-auto max-w-md text-center">
              <p className="text-body font-semibold">Ask me to find jobs, explain a match, or remember what you want.</p>
              <p className="mt-2 text-body-sm">Try: “Find remote data analyst roles” or “I only want hybrid jobs in Pune”.</p>
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`max-w-[85%] rounded-cards p-3 ${m.role === "user" ? "self-end bg-forest-ink text-cream-paper" : "self-start bg-sticky-note-mint"}`}>
              <p className="whitespace-pre-wrap text-body-sm">{m.content}</p>
              {m.role === "assistant" && m.tools && <ToolTrace tools={m.tools} />}
            </div>
          ))}
          {sending && <p role="status" className="self-start text-caption">Working on it…</p>}
          {error && <p role="alert" className="rounded-cards border border-terracotta p-3 text-body-sm text-terracotta">{error}</p>}
        </div>
        <form className="flex gap-3 border-t border-forest-ink/40 p-4" onSubmit={(e) => { e.preventDefault(); void send(); }}>
          <textarea
            aria-label="Message"
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(); } }}
            maxLength={4000}
            placeholder="Message the career agent…"
            className="flex-1 resize-none rounded-buttons border border-forest-ink bg-cream-paper p-3 text-body-sm"
          />
          <Button type="submit" size="sm" disabled={sending || !input.trim()}>Send</Button>
        </form>
      </section>
    </div>
  );
}
