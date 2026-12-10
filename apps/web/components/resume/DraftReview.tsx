"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ErrorState, LoadingState } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { draftsApi, exportApi } from "@/services";

type Decision = "pending" | "accepted" | "rejected";

export function DraftReview({ draftId }: { draftId: string }) {
  const { data, error, loading, refetch } = useQuery(() => draftsApi.get(draftId), [draftId]);
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [actionError, setActionError] = useState<string | null>(null);

  if (loading && !data) return <LoadingState label="Loading draft" />;
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  if (!data) return null;
  const d = data;

  async function decide(changeId: string, decision: Decision) {
    setActionError(null);
    try {
      await draftsApi.decide(d.id, changeId, decision);
      setDecisions((s) => ({ ...s, [changeId]: decision }));
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Could not save your decision");
    }
  }

  async function download(format: "md" | "txt") {
    setActionError(null);
    try {
      const text = await exportApi.draft(d.id, format);
      const url = URL.createObjectURL(new Blob([text], { type: format === "md" ? "text/markdown" : "text/plain" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `tailored-resume.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Export failed");
    }
  }

  return (
    <div className="flex flex-col gap-8">
      <div className="grid gap-4 md:grid-cols-2">
        <Card tone="mint">
          <h2 className="text-[20px] font-bold">Evidenced in your resume</h2>
          <div className="mt-2 flex flex-wrap gap-2">{d.matched_skills.map((s) => <Tag key={s} mono>{s}</Tag>)}{!d.matched_skills.length && <span className="text-body-sm">None found</span>}</div>
          {d.unverified_skills.length > 0 && <p className="mt-3 text-caption">Only mentioned in text (not listed as skills): {d.unverified_skills.join(", ")}</p>}
        </Card>
        <Card tone="plain">
          <h2 className="text-[20px] font-bold">Not evidenced</h2>
          <div className="mt-2 flex flex-wrap gap-2">{d.missing_skills.map((s) => <Tag key={s} tone="terracotta" mono>{s}</Tag>)}{!d.missing_skills.length && <span className="text-body-sm">None</span>}</div>
        </Card>
      </div>

      {d.notes.map((n) => <p key={n} className="text-body-sm">{n}</p>)}
      {d.rejected_claims.length > 0 && (
        <p className="rounded-cards bg-highlighter-yellow/70 p-3 text-caption">
          {d.rejected_claims.length} {d.rejected_claims.length === 1 ? "suggestion was" : "suggestions were"} discarded because {d.rejected_claims.length === 1 ? "it" : "they"} added claims not supported by your resume.
        </p>
      )}

      <section aria-labelledby="changes">
        <h2 id="changes" className="text-[24px] font-bold">Suggested changes</h2>
        {d.changes.length === 0 && <p className="mt-3 text-body-sm">No suggested changes for this job.</p>}
        <div className="mt-4 flex flex-col gap-4">
          {d.changes.map((c) => {
            const decision = decisions[c.id] ?? (c.decision as Decision);
            return (
              <Card key={c.id} role="article" aria-label={c.context} tone="plain" className="flex flex-col gap-3">
                <p className="font-mono text-[12px]">{c.section} · {c.context}</p>
                <div className="grid gap-3 md:grid-cols-2">
                  <div className="rounded-cards bg-whisper-gray p-3"><p className="text-[12px] font-semibold uppercase">Before</p><p className="mt-1 text-body-sm">{c.original_text}</p></div>
                  <div className="rounded-cards bg-sticky-note-mint p-3"><p className="text-[12px] font-semibold uppercase">After</p><p className="mt-1 text-body-sm">{c.suggested_text}</p></div>
                </div>
                <p className="font-mono text-[12px]">↳ {(c.evidence as { source?: string }).source}</p>
                <div className="flex items-center gap-3">
                  <Button size="sm" variant={decision === "accepted" ? "pastel" : "outline"} onClick={() => decide(c.id, "accepted")}>Accept</Button>
                  <Button size="sm" variant="outline" onClick={() => decide(c.id, "rejected")}>Reject</Button>
                  <span className="text-caption font-semibold">{decision === "accepted" ? "Accepted" : decision === "rejected" ? "Rejected" : "Pending review"}</span>
                </div>
              </Card>
            );
          })}
        </div>
      </section>

      {actionError && <p role="alert" className="text-body-sm text-terracotta">{actionError}</p>}
      <div className="flex flex-wrap gap-3">
        <Button onClick={() => download("md")}>Export Markdown</Button>
        <Button variant="outline" onClick={() => download("txt")}>Export text</Button>
      </div>
      <p className="text-caption">Exports apply only the changes you accepted. Your original resume is never modified.</p>
    </div>
  );
}
