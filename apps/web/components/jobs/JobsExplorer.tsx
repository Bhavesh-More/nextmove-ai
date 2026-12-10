"use client";

import { MapPin, Search, SlidersHorizontal } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Chip, Segmented } from "@/components/ui/Chip";
import { EmptyState, ErrorState, ListSkeleton } from "@/components/ui/State";
import { useQuery } from "@/hooks/useQuery";
import { useSavedJobs } from "@/hooks/useSavedJobs";
import { jobsApi } from "@/services";
import { JobCard } from "./JobCard";

const PAGE_SIZE = 10;
const EMPLOYMENT: [string, string][] = [["", "Any"], ["full_time", "Full-time"], ["internship", "Internship"], ["contract", "Contract"], ["part_time", "Part-time"]];

interface Params {
  q: string;
  location: string;
  employment: string;
  remote: boolean;
  sort: "relevance" | "newest";
  source: "all" | "live" | "demo";
  page: number;
}
const INITIAL: Params = { q: "", location: "", employment: "", remote: false, sort: "relevance", source: "all", page: 1 };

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
        demo: params.source === "all" ? undefined : params.source === "demo",
        page: params.page,
        page_size: PAGE_SIZE,
      }),
    [JSON.stringify(params)],
  );

  const update = (patch: Partial<Params>) => setParams((p) => ({ ...p, ...patch, page: patch.page ?? 1 }));
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;
  const activeFilters = (params.employment ? 1 : 0) + (params.remote ? 1 : 0) + (params.location ? 1 : 0) + (params.source !== "all" ? 1 : 0);

  return (
    <div className="flex flex-col gap-5">
      <form
        role="search"
        className="flex flex-col gap-2 rounded-[14px] border border-forest-ink/20 bg-cream-paper p-2 transition-colors focus-within:border-forest-ink sm:flex-row sm:items-center"
        onSubmit={(e) => { e.preventDefault(); update({ q: draft.q.trim(), location: draft.location.trim() }); }}
      >
        <label className="flex min-w-0 flex-1 items-center gap-2.5 px-3">
          <Search aria-hidden="true" className="size-[18px] shrink-0 text-forest-ink/60" />
          <input
            type="search"
            aria-label="Search jobs"
            placeholder="Describe the work: “build mobile apps”, “data pipelines”…"
            value={draft.q}
            onChange={(e) => setDraft({ ...draft, q: e.target.value })}
            className="h-11 w-full bg-transparent text-body-sm placeholder:text-forest-ink/45 focus:outline-none"
          />
        </label>
        <label className="flex items-center gap-2 border-forest-ink/15 px-3 sm:w-48 sm:border-l">
          <MapPin aria-hidden="true" className="size-4 shrink-0 text-forest-ink/60" />
          <input
            aria-label="Location"
            placeholder="Any location"
            value={draft.location}
            onChange={(e) => setDraft({ ...draft, location: e.target.value })}
            className="h-11 w-full bg-transparent text-body-sm placeholder:text-forest-ink/45 focus:outline-none"
          />
        </label>
        <Button type="submit" size="md">Search</Button>
      </form>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <SlidersHorizontal aria-hidden="true" className="size-4 text-forest-ink/60" />
        <div role="group" aria-label="Employment type" className="flex flex-wrap gap-2">
          {EMPLOYMENT.map(([value, text]) => (
            <Chip key={value || "any"} pressed={params.employment === value} onClick={() => update({ employment: value })}>{text}</Chip>
          ))}
        </div>
        <Chip pressed={params.remote} onClick={() => update({ remote: !params.remote })}>Remote only</Chip>
        <div className="ml-auto flex items-center gap-3">
          {activeFilters > 0 && (
            <button type="button" className="press text-caption underline underline-offset-4" onClick={() => { setDraft({ q: draft.q, location: "" }); update({ employment: "", remote: false, location: "", source: "all" }); }}>
              Clear filters
            </button>
          )}
          <Segmented label="Source" value={params.source} onChange={(source) => update({ source })} options={[["all", "All"], ["live", "Real postings"], ["demo", "Demo"]]} />
          <Segmented label="Sort by" value={params.sort} onChange={(sort) => update({ sort })} options={[["relevance", "Relevance"], ["newest", "Newest"]]} />
        </div>
      </div>

      <div className="flex items-baseline justify-between text-caption text-forest-ink/70" aria-live="polite">
        <span>{data ? `${data.total} jobs` : " "}</span>
        <span>{params.source === "live" ? "Real postings from public job boards" : params.source === "demo" ? "Fictional demonstration listings" : "Real postings plus fictional demonstration listings"}</span>
      </div>

      {saveError && <p role="alert" className="rounded-cards border border-terracotta p-3 text-body-sm text-terracotta">{saveError}</p>}

      {loading && !data && <ListSkeleton rows={5} label="Loading jobs" />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && data.items.length === 0 && !error && (
        <EmptyState title="No jobs match these filters" hint="Try a broader description, remove a filter, or ask the agent to help refine it." />
      )}
      {data && data.items.length > 0 && (
        <div className={`grid gap-3 transition-opacity duration-200 ${loading ? "opacity-60" : "opacity-100"}`} aria-busy={loading}>
          {data.items.map((j, i) => (
            <div key={j.id} className="animate-rise" style={{ animationDelay: `${Math.min(i, 6) * 35}ms` }}>
              <JobCard job={j} saved={saved.has(j.id)} busy={busy === j.id} onToggleSave={() => toggle(j.id, saved.has(j.id))} />
            </div>
          ))}
        </div>
      )}

      {data && data.total > PAGE_SIZE && (
        <nav aria-label="Pagination" className="flex items-center justify-between pt-2">
          <Button variant="outline" size="sm" disabled={params.page <= 1} onClick={() => update({ page: params.page - 1 })}>Previous</Button>
          <span className="tnum text-caption text-forest-ink/70">Page {params.page} of {pages}</span>
          <Button variant="outline" size="sm" disabled={params.page >= pages} onClick={() => update({ page: params.page + 1 })}>Next</Button>
        </nav>
      )}
    </div>
  );
}
