import { MessageSquarePlus } from "lucide-react";
import type { ThreadOut } from "@/types/api";

function bucket(iso: string, now = new Date()): string {
  const days = Math.floor((now.getTime() - new Date(iso).getTime()) / 86_400_000);
  return days < 1 ? "Today" : days < 2 ? "Yesterday" : days < 8 ? "Previous 7 days" : "Older";
}
const ORDER = ["Today", "Yesterday", "Previous 7 days", "Older"];

/** Second sidebar: past conversations, newest first, grouped by day. */
export function HistoryPanel({ threads, activeId, onOpen, onNew }: { threads: ThreadOut[] | undefined; activeId: string | null; onOpen: (id: string) => void; onNew: () => void }) {
  const sorted = [...(threads ?? [])].sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  const groups = ORDER.map((g) => [g, sorted.filter((t) => bucket(t.updated_at) === g)] as const).filter(([, l]) => l.length);
  return (
    <div className="flex h-full flex-col">
      <div className="p-3">
        <button type="button" onClick={onNew} className="press flex min-h-10 w-full items-center gap-2 rounded-buttons bg-forest-ink px-3.5 text-caption font-medium text-cream-paper">
          <MessageSquarePlus aria-hidden="true" className="size-4" /> New conversation
        </button>
      </div>
      <nav aria-label="Conversation history" className="flex-1 overflow-y-auto px-2 pb-4">
        {groups.map(([name, list]) => (
          <section key={name} className="mt-3 first:mt-0">
            <h2 className="px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wide text-forest-ink/50">{name}</h2>
            <ul className="flex flex-col gap-0.5">
              {list.map((t) => (
                <li key={t.id}>
                  <button
                    type="button"
                    onClick={() => onOpen(t.id)}
                    aria-current={activeId === t.id ? "true" : undefined}
                    className={`press w-full truncate rounded-buttons px-2.5 py-2 text-left text-caption ${activeId === t.id ? "bg-sticky-note-mint font-medium" : "hover:bg-forest-ink/[0.05]"}`}
                  >
                    {t.title}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
        {threads && threads.length === 0 && <p className="px-2.5 py-2 text-caption text-forest-ink/60">No conversations yet</p>}
      </nav>
    </div>
  );
}
