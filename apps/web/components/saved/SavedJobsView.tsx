"use client";

import { Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { SelectField } from "@/components/ui/Field";
import { EmptyState, ErrorState, ListSkeleton } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { savedApi } from "@/services";

const STATUSES: [string, string][] = [["saved", "Saved"], ["applied", "Applied"], ["interviewing", "Interviewing"], ["offer", "Offer"], ["rejected", "Rejected"]];

export function SavedJobsView() {
  const { data, error, loading, refetch } = useQuery(() => savedApi.list(), []);
  const [removed, setRemoved] = useState<Set<string>>(new Set());
  const [statuses, setStatuses] = useState<Record<string, string>>({});
  const [actionError, setActionError] = useState<string | null>(null);

  if (loading && !data) return <ListSkeleton rows={3} label="Loading saved jobs" />;
  if (error) return <ErrorState error={error} onRetry={refetch} />;
  const items = (data?.items ?? []).filter((i) => !removed.has(i.job_id));
  if (items.length === 0) {
    return <EmptyState title="No saved jobs" hint="Save jobs you like and track them here." action={<Button href="/app/jobs">Browse jobs</Button>} />;
  }

  async function setStatus(id: string, status: string) {
    setActionError(null);
    try {
      await savedApi.setStatus(id, status);
      setStatuses((s) => ({ ...s, [id]: status }));
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Could not update status");
    }
  }
  async function remove(id: string) {
    setActionError(null);
    try {
      await savedApi.remove(id);
      setRemoved((s) => new Set(s).add(id));
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "Could not remove job");
    }
  }

  return (
    <div className="flex flex-col gap-3">
      {actionError && <p role="alert" className="text-body-sm text-terracotta">{actionError}</p>}
      {items.map((i) => (
        <article key={i.job_id} aria-label={i.job.title} className="press relative flex flex-wrap items-center gap-4 rounded-cards border border-forest-ink/15 p-4 hover:border-forest-ink/40 sm:flex-nowrap sm:p-5">
          <Monogram name={i.job.company} />
          <div className="min-w-0 flex-1 basis-48">
            <h3 className="text-[17px] font-semibold leading-snug">
              <Link href={`/app/jobs/${i.job_id}`} className="after:absolute after:inset-0 after:content-['']">{i.job.title}</Link>
            </h3>
            <p className="text-caption text-forest-ink/70">{i.job.company}{i.job.location_raw ? ` · ${i.job.location_raw}` : ""}</p>
          </div>
          <div className="relative z-10 flex items-center gap-3">
            {i.match.excluded ? <p className="max-w-16 text-center text-[11px] font-semibold leading-tight text-terracotta">Excluded by your preferences</p> : <MatchRing value={i.match.overall_score} label="Match score" />}
            <SelectField label="Status" options={STATUSES} value={statuses[i.job_id] ?? i.status} onChange={(e) => setStatus(i.job_id, e.target.value)} />
            <button type="button" aria-label="Remove from saved" onClick={() => remove(i.job_id)} className="press grid size-10 place-items-center rounded-full text-forest-ink/70 hover:bg-terracotta/10 hover:text-terracotta">
              <Trash2 aria-hidden="true" className="size-[18px]" />
            </button>
          </div>
        </article>
      ))}
    </div>
  );
}
