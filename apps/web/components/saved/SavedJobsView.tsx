"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { SelectField } from "@/components/ui/Field";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/State";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { useQuery } from "@/hooks/useQuery";
import { savedApi } from "@/services";

const STATUSES: [string, string][] = [["saved", "Saved"], ["applied", "Applied"], ["interviewing", "Interviewing"], ["offer", "Offer"], ["rejected", "Rejected"]];

export function SavedJobsView() {
  const { data, error, loading, refetch } = useQuery(() => savedApi.list(), []);
  const [removed, setRemoved] = useState<Set<string>>(new Set());
  const [statuses, setStatuses] = useState<Record<string, string>>({});
  const [actionError, setActionError] = useState<string | null>(null);

  if (loading && !data) return <LoadingState label="Loading saved jobs" />;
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
    <div className="flex flex-col gap-4">
      {actionError && <p role="alert" className="text-body-sm text-terracotta">{actionError}</p>}
      {items.map((i) => (
        <Card key={i.job_id} role="article" aria-label={i.job.title} tone="plain" className="flex flex-col gap-3">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h3 className="text-[20px] font-bold"><Link href={`/app/jobs/${i.job_id}`} className="hover:underline">{i.job.title}</Link></h3>
              <p className="text-body-sm">{i.job.company} · {i.job.location_raw ?? "Location not listed"}</p>
            </div>
            <div className="flex items-end gap-3">
              <SelectField label="Status" options={STATUSES} value={statuses[i.job_id] ?? i.status} onChange={(e) => setStatus(i.job_id, e.target.value)} />
              <Button variant="outline" onClick={() => remove(i.job_id)}>Remove</Button>
            </div>
          </div>
          {i.match.excluded ? <p className="text-caption font-semibold text-terracotta">Excluded by your preferences</p> : <ScoreBar label="Match score" value={i.match.overall_score} emphasis />}
        </Card>
      ))}
    </div>
  );
}
