"use client";

import { ArrowLeft, ExternalLink, Wand2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Monogram } from "@/components/ui/Monogram";
import { EmptyState, ErrorState, ListSkeleton } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { jobsApi, resumesApi } from "@/services";
import { ApiError } from "@/lib/api";
import { FitSummary, RecommendationList, RequirementList, StrengthsAndGaps } from "./FitParts";

/** "Review my resume for this job": fit score, evidence per requirement, and prioritised changes. */
export function ResumeReviewView({ jobId }: { jobId: string }) {
  const router = useRouter();
  const job = useQuery(() => jobsApi.get(jobId), [jobId]);
  const fit = useQuery(() => jobsApi.resumeFit(jobId), [jobId]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function tailor() {
    if (!fit.data) return;
    setBusy(true);
    setErr(null);
    try {
      const d = await resumesApi.tailor(fit.data.resume_id, jobId);
      router.push(`/app/resume/drafts/${d.id}`);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not create the draft");
      setBusy(false);
    }
  }

  const j = job.data;
  const noResume = fit.error instanceof ApiError && fit.error.status === 404;
  return (
    <div className="animate-fade">
      <Link href={`/app/jobs/${jobId}`} className="press -ml-2 inline-flex items-center gap-1.5 rounded-buttons px-2 py-1.5 text-caption text-forest-ink/75 hover:bg-forest-ink/[0.05] hover:text-forest-ink">
        <ArrowLeft aria-hidden="true" className="size-4" /> Back to the job
      </Link>

      <header className="mt-6 flex flex-wrap items-start gap-4">
        {j && <Monogram name={j.company} size={52} />}
        <div className="min-w-0 flex-1 basis-72">
          <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/55">Resume review</p>
          <h1 className="font-display text-[30px] leading-[1.08] tracking-[0.04em] sm:text-[38px]">{j ? j.title : "Loading…"}</h1>
          {j && (
            <p className="mt-2 flex flex-wrap items-center gap-2 text-body-sm text-forest-ink/80">
              {j.company}{j.location_raw ? ` · ${j.location_raw}` : ""}
              {j.is_demo ? <Tag tone="yellow" mono>demo listing</Tag> : <Tag tone="mint">live posting</Tag>}
            </p>
          )}
        </div>
        {j?.url && !j.is_demo && (
          <Button variant="outline" size="sm" href={j.url}>View original posting <ExternalLink aria-hidden="true" className="ml-1.5 size-3.5" /></Button>
        )}
      </header>

      <div className="mt-8 flex flex-col gap-10">
        {fit.loading && !fit.data && <ListSkeleton rows={3} label="Reviewing your resume" />}
        {noResume && (
          <EmptyState title="Upload a resume to get a review" hint="We compare your resume with this posting line by line. It takes a PDF and about a minute." action={<Button href="/app/resume">Upload a resume</Button>} />
        )}
        {fit.error && !noResume && <ErrorState error={fit.error} onRetry={fit.refetch} />}
        {fit.data && (
          <>
            <FitSummary fit={fit.data} />
            <StrengthsAndGaps fit={fit.data} />
            <RecommendationList fit={fit.data} />
            <RequirementList items={fit.data.requirements} />
            <section aria-labelledby="tailor" className="rounded-cards bg-sticky-note-blush/50 p-6">
              <h2 id="tailor" className="text-[20px] font-semibold">Want help rewording your bullets?</h2>
              <p className="mt-1 max-w-xl text-body-sm text-forest-ink/80">We can suggest rewrites of bullets you already have, in this posting&apos;s vocabulary. Nothing is invented and nothing is applied until you accept it.</p>
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <Button loading={busy} onClick={tailor}><Wand2 aria-hidden="true" className="mr-2 size-4" />Create tailored suggestions</Button>
                {err && <p role="alert" className="text-caption text-terracotta">{err}</p>}
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
