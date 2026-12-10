"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { SelectField, TextField } from "@/components/ui/Field";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { useSavedJobs } from "@/hooks/useSavedJobs";
import { jobsApi } from "@/services";
import { JobCard } from "./JobCard";

const PAGE_SIZE = 10;

interface Params {
  q: string;
  location: string;
  employment: string;
  remote: boolean;
  sort: "relevance" | "newest";
  page: number;
}
const INITIAL: Params = { q: "", location: "", employment: "", remote: false, sort: "relevance", page: 1 };

export function JobsExplorer() {
  const [params, setParams] = useState<Params>(INITIAL);
  const [draft, setDraft] = useState({ q: "", location: "" });
  const { saved, busy, error: saveError, toggle } = useSavedJobs();

  const { data, error, loading, refetch } = useQuery(
    () =>
      jobsApi.list({
        q: params.q,
        location: params.location,
        employment_type: params.employment ? [params.employment] : [],
        work_mode: params.remote ? ["remote"] : [],
        sort: params.sort,
        page: params.page,
        page_size: PAGE_SIZE,
      }),
    [JSON.stringify(params)],
  );

  const update = (patch: Partial<Params>) => setParams((p) => ({ ...p, ...patch, page: patch.page ?? 1 }));
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="flex flex-col gap-6">
      <form
        role="search"
        className="grid gap-4 rounded-cards border border-forest-ink/80 p-4 md:grid-cols-[1fr_200px_auto] md:items-end"
        onSubmit={(e) => { e.preventDefault(); update({ q: draft.q.trim(), location: draft.location.trim() }); }}
      >
        <TextField label="Search jobs" type="search" placeholder="e.g. react frontend, data pipelines" value={draft.q} onChange={(e) => setDraft({ ...draft, q: e.target.value })} />
        <TextField label="Location" placeholder="Pune" value={draft.location} onChange={(e) => setDraft({ ...draft, location: e.target.value })} />
        <Button type="submit" arrow size="sm">Search</Button>
      </form>

      <div className="flex flex-wrap items-end gap-4">
        <SelectField label="Employment type" value={params.employment} onChange={(e) => update({ employment: e.target.value })}
          options={[["", "Any"], ["full_time", "Full-time"], ["part_time", "Part-time"], ["contract", "Contract"], ["internship", "Internship"]]} />
        <SelectField label="Sort by" value={params.sort} onChange={(e) => update({ sort: e.target.value as Params["sort"] })}
          options={[["relevance", "Relevance"], ["newest", "Newest"]]} />
        <label className="flex items-center gap-2 pb-2 text-body-sm">
          <input type="checkbox" checked={params.remote} onChange={(e) => update({ remote: e.target.checked })} />
          Remote only
        </label>
        {data && <p className="ml-auto pb-2 text-caption">{data.total} jobs · {Math.round(data.latency_ms)} ms</p>}
      </div>

      {saveError && <p role="alert" className="rounded-cards border border-terracotta p-3 text-body-sm text-terracotta">{saveError}</p>}

      {loading && !data && <LoadingState label="Loading jobs" />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && data.items.length === 0 && !error && (
        <EmptyState title="No jobs match these filters" hint="Try a broader search, remove a filter, or ask the agent to help refine it." />
      )}
      {data && data.items.length > 0 && (
        <div className="grid gap-4" aria-busy={loading}>
          {data.items.map((j) => (
            <JobCard key={j.id} job={j} saved={saved.has(j.id)} busy={busy === j.id} onToggleSave={() => toggle(j.id, saved.has(j.id))} />
          ))}
        </div>
      )}

      {data && data.total > PAGE_SIZE && (
        <nav aria-label="Pagination" className="flex items-center justify-between">
          <Button variant="outline" disabled={params.page <= 1} onClick={() => update({ page: params.page - 1 })}>Previous</Button>
          <span className="text-caption">Page {params.page} of {pages}</span>
          <Button variant="outline" disabled={params.page >= pages} onClick={() => update({ page: params.page + 1 })}>Next</Button>
        </nav>
      )}
    </div>
  );
}
