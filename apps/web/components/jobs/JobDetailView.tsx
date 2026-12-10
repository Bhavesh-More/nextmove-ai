"use client";

import { ArrowLeft, ArrowRight, ClipboardCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { ErrorState, ListSkeleton, LoadingState } from "@/components/ui/State";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { useSavedJobs } from "@/hooks/useSavedJobs";
import { jobsApi, resumesApi } from "@/services";
import { EMPLOYMENT_LABEL } from "./JobCard";
import { FormattedDescription } from "./FormattedDescription";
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
  const fit = useQuery(() => jobsApi.resumeFit(jobId).catch(() => null), [jobId]);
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
    <div className="animate-fade">
      <Link href="/app/jobs" className="press -ml-2 inline-flex items-center gap-1.5 rounded-buttons px-2 py-1.5 text-caption text-forest-ink/75 hover:bg-forest-ink/[0.05] hover:text-forest-ink">
        <ArrowLeft aria-hidden="true" className="size-4" /> All jobs
      </Link>
      <div className="mt-6 grid gap-10 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <article className="flex min-w-0 flex-col gap-8">
          <header>
            <div className="flex items-start gap-4">
              <Monogram name={j.company} size={56} />
              <div className="min-w-0">
                <h1 className="font-display text-[30px] leading-[1.08] tracking-[0.04em] sm:text-[40px]">{j.title}</h1>
                <p className="mt-2 text-body-sm text-forest-ink/80">
                  {j.company}{j.location_raw ? ` · ${j.location_raw}` : ""}
                </p>
              </div>
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-1.5">
              {j.is_demo ? <Tag tone="yellow" mono>demo listing</Tag> : <Tag tone="mint">live posting</Tag>}
              <Tag tone="mint">{EMPLOYMENT_LABEL[j.employment_type] ?? j.employment_type}</Tag>
              {j.work_mode !== "unknown" && <Tag tone="teal">{j.work_mode}</Tag>}
              {(j.experience_min_years != null || j.experience_max_years != null) && <Tag>{experienceLabel(j.experience_min_years, j.experience_max_years)}</Tag>}
            </div>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Button aria-pressed={isSaved} variant={isSaved ? "outline" : "primary"} loading={busy === j.id} onClick={() => toggle(j.id, isSaved)}>{isSaved ? "Saved" : "Save job"}</Button>
              <Button variant="pastel" tone="mint" href={`/app/jobs/${j.id}/review`}><ClipboardCheck aria-hidden="true" className="mr-2 size-4" />Review my resume</Button>
              {parsedResume && <Button variant="pastel" tone="blush" loading={tailoring} onClick={tailor}>Tailor my resume</Button>}
              {j.url && !j.is_demo && <Button variant="ghost" href={j.url}>View original listing</Button>}
            </div>
            {saveError && <p role="alert" className="mt-3 text-caption text-terracotta">{saveError}</p>}
            {tailorError && <p role="alert" className="mt-3 text-caption text-terracotta">{tailorError}</p>}
            {!resumes.loading && !parsedResume && !resumes.error && (
              <p className="mt-3 text-caption text-forest-ink/70">
                To tailor a resume for this job, <Link className="underline underline-offset-4" href="/app/resume">upload a resume</Link> first.
              </p>
            )}
          </header>

          <section aria-labelledby="requirements">
            <h2 id="requirements" className="text-[20px] font-semibold">Requirements</h2>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {j.required_skills.length ? j.required_skills.map((s) => <Tag key={s} mono>{s}</Tag>) : <span className="text-body-sm text-forest-ink/70">None detected</span>}
            </div>
            {j.preferred_skills.length > 0 && (
              <>
                <h3 className="mt-5 text-caption font-semibold text-forest-ink/75">Nice to have</h3>
                <div className="mt-2 flex flex-wrap gap-1.5">{j.preferred_skills.map((s) => <Tag key={s} mono>{s}</Tag>)}</div>
              </>
            )}
          </section>

          <section aria-labelledby="description">
            <h2 id="description" className="mb-3 text-[20px] font-semibold">Description</h2>
            <FormattedDescription text={j.description} />
          </section>
        </article>

        <aside aria-label="Match analysis" className="min-w-0 lg:sticky lg:top-24 lg:self-start">
          {fit.data && (
            <Link href={`/app/jobs/${j.id}/review`} className="press mb-6 flex items-center gap-4 rounded-cards border border-forest-ink/20 p-4 hover:border-forest-ink/50">
              <MatchRing value={fit.data.fit_score} size={56} label="Resume fit" />
              <div className="min-w-0 flex-1">
                <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/55">Your resume for this job</p>
                <p className="font-semibold">{fit.data.outlook.label}</p>
                <p className="truncate text-caption text-forest-ink/70">
                  {fit.data.requirements.filter((r) => r.required && r.status === "missing").length} required skills missing · see what to change
                </p>
              </div>
              <ArrowRight aria-hidden="true" className="size-4 shrink-0" />
            </Link>
          )}
          {match.loading && !match.data && <ListSkeleton rows={3} label="Scoring your match" />}
          {match.error && <ErrorState error={match.error} onRetry={match.refetch} />}
          {match.data && <MatchBreakdown match={match.data} />}
        </aside>
      </div>
    </div>
  );
}
