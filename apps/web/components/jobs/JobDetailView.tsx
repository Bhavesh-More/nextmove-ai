"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { ErrorState, LoadingState } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { useSavedJobs } from "@/hooks/useSavedJobs";
import { jobsApi, resumesApi } from "@/services";
import { EMPLOYMENT_LABEL } from "./JobCard";
import { MatchBreakdown } from "./MatchBreakdown";

function experienceLabel(min: number | null | undefined, max: number | null | undefined): string {
  const lo = min ?? 0;
  if (lo === 0 && max === 0) return "Entry level (no prior experience required)";
  if (max == null) return `${lo}+ years`;
  return lo === max ? `${lo} years` : `${lo}–${max} years`;
}

export function JobDetailView({ jobId }: { jobId: string }) {
  const router = useRouter();
  const job = useQuery(() => jobsApi.get(jobId), [jobId]);
  const match = useQuery(() => jobsApi.match(jobId), [jobId]);
  const resumes = useQuery(() => resumesApi.list(), []);
  const { saved, busy, error: saveError, toggle } = useSavedJobs();
  const [tailoring, setTailoring] = useState(false);
  const [tailorError, setTailorError] = useState<string | null>(null);

  if (job.loading && !job.data) return <LoadingState label="Loading job" />;
  if (job.error) return <ErrorState error={job.error} onRetry={job.refetch} />;
  const j = job.data!;
  const isSaved = saved.has(j.id);
  const parsedResume = resumes.data?.items.find((r) => r.status === "parsed");

  async function tailor() {
    if (!parsedResume) return;
    setTailoring(true);
    setTailorError(null);
    try {
      const draft = await resumesApi.tailor(parsedResume.id, jobId);
      router.push(`/app/resume/drafts/${draft.id}`);
    } catch (e) {
      setTailorError(e instanceof Error ? e.message : "Could not create the draft");
      setTailoring(false);
    }
  }

  return (
    <div className="grid gap-10 lg:grid-cols-[1.4fr_1fr]">
      <article className="flex flex-col gap-6">
        <div>
          <Link href="/app/jobs" className="text-caption underline">← All jobs</Link>
          <h1 className="mt-3 font-display text-[40px] leading-[1.1] tracking-[0.04em]">{j.title}</h1>
          <p className="mt-2 text-body">{j.company} · {j.location_raw ?? "Location not listed"}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {j.is_demo && <Tag tone="yellow" mono>demo listing</Tag>}
            <Tag tone="mint">{EMPLOYMENT_LABEL[j.employment_type] ?? j.employment_type}</Tag>
            {j.work_mode !== "unknown" && <Tag tone="teal">{j.work_mode}</Tag>}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Button aria-pressed={isSaved} loading={busy === j.id} onClick={() => toggle(j.id, isSaved)}>{isSaved ? "Saved" : "Save job"}</Button>
          {parsedResume && <Button variant="pastel" tone="blush" loading={tailoring} onClick={tailor}>Tailor my resume</Button>}
          {j.url && !j.is_demo && <Button variant="outline" href={j.url}>View original listing</Button>}
        </div>
        {saveError && <p role="alert" className="text-caption text-terracotta">{saveError}</p>}
        {tailorError && <p role="alert" className="text-caption text-terracotta">{tailorError}</p>}
        {!resumes.loading && !parsedResume && !resumes.error && (
          <p className="text-caption">
            To tailor a resume for this job, <Link className="underline" href="/app/resume">upload a resume</Link> first.
          </p>
        )}

        <section aria-labelledby="requirements">
          <h2 id="requirements" className="text-[20px] font-bold">Requirements</h2>
          <div className="mt-2 flex flex-wrap gap-2">
            {j.required_skills.length ? j.required_skills.map((s) => <Tag key={s} mono>{s}</Tag>) : <span className="text-body-sm">None detected</span>}
          </div>
          {j.preferred_skills.length > 0 && (
            <>
              <h3 className="mt-4 text-body-sm font-semibold">Nice to have</h3>
              <div className="mt-2 flex flex-wrap gap-2">{j.preferred_skills.map((s) => <Tag key={s} mono>{s}</Tag>)}</div>
            </>
          )}
          {(j.experience_min_years != null || j.experience_max_years != null) && (
            <p className="mt-4 text-body-sm">Experience: {experienceLabel(j.experience_min_years, j.experience_max_years)}</p>
          )}
        </section>

        <section aria-labelledby="description">
          <h2 id="description" className="text-[20px] font-bold">Description</h2>
          {/* Third-party text: rendered as plain text, never as HTML. */}
          <p className="mt-2 max-w-[640px] whitespace-pre-wrap text-body-sm">{j.description}</p>
        </section>
      </article>

      <aside aria-label="Match analysis">
        {match.loading && !match.data && <LoadingState label="Scoring your match" />}
        {match.error && <ErrorState error={match.error} onRetry={match.refetch} />}
        {match.data && <MatchBreakdown match={match.data} />}
      </aside>
    </div>
  );
}
