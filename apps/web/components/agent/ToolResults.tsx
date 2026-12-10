import { ArrowUpRight, ClipboardCheck } from "lucide-react";
import Link from "next/link";
import { EMPLOYMENT_LABEL } from "@/components/jobs/JobCard";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { Tag } from "@/components/ui/Tag";

export interface ToolCall {
  tool: string;
  ok: boolean;
  error?: { code?: string; message?: string } | null;
  output?: Record<string, unknown> | null;
}

interface Brief {
  id: string;
  title: string;
  company: string;
  location?: string | null;
  work_mode?: string;
  employment_type?: string;
  is_demo?: boolean;
  match_score?: number | null;
  excluded?: boolean;
}
export interface JobResult { brief: Brief; score: number | null; missing: string[] }
export interface ReviewResult {
  job: Brief; fit_score: number; outlook: string; missing_required: string[]; weak_required: string[]; top_fixes: string[];
}

const asBrief = (v: unknown): Brief | null => {
  const b = v as Brief | undefined;
  return b && typeof b.id === "string" && typeof b.title === "string" ? b : null;
};

/** Pulls the jobs the agent actually looked at out of its tool trace, so the UI shows them as cards. */
export function extractResults(tools: ToolCall[] | undefined): { jobs: JobResult[]; review: ReviewResult | null } {
  const jobs = new Map<string, JobResult>();
  let review: ReviewResult | null = null;
  for (const t of tools ?? []) {
    if (!t.ok || !t.output) continue;
    const o = t.output as Record<string, unknown>;
    if (t.tool === "search_jobs" && Array.isArray(o.jobs)) {
      for (const j of o.jobs) { const b = asBrief(j); if (b) jobs.set(b.id, { brief: b, score: b.excluded ? null : (b.match_score ?? null), missing: [] }); }
    } else if ((t.tool === "get_recommendations" || t.tool === "get_saved_jobs") && Array.isArray(o.items)) {
      for (const it of o.items as Record<string, unknown>[]) {
        const b = asBrief(it.job);
        if (b) jobs.set(b.id, { brief: b, score: typeof it.overall_score === "number" && !it.excluded ? it.overall_score : (b.match_score ?? null), missing: Array.isArray(it.missing_skills) ? (it.missing_skills as string[]).slice(0, 3) : [] });
      }
    } else if (t.tool === "review_resume_for_job" && asBrief(o.job) && typeof o.fit_score === "number") {
      review = o as unknown as ReviewResult;
    }
  }
  return { jobs: [...jobs.values()].slice(0, 5), review };
}

export function JobResultCard({ r }: { r: JobResult }) {
  const b = r.brief;
  return (
    <li className="flex flex-wrap items-center gap-x-3.5 gap-y-3 rounded-cards border border-forest-ink/15 bg-cream-paper p-3.5">
      <Monogram name={b.company} size={40} />
      <div className="min-w-0 flex-1 basis-44">
        <Link href={`/app/jobs/${b.id}`} className="block truncate font-semibold leading-snug hover:underline">{b.title}</Link>
        <p className="truncate text-caption text-forest-ink/70">{b.company}{b.location ? ` · ${b.location}` : ""}</p>
        <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
          {b.employment_type && <Tag tone="mint">{EMPLOYMENT_LABEL[b.employment_type] ?? b.employment_type}</Tag>}
          {b.work_mode && b.work_mode !== "unknown" && <Tag tone="teal">{b.work_mode}</Tag>}
          {b.is_demo && <Tag tone="yellow" mono>demo</Tag>}
          {r.missing.length > 0 && <span className="text-[12px] text-forest-ink/65">Missing: {r.missing.join(", ")}</span>}
        </div>
      </div>
      <div className="flex w-full shrink-0 flex-row-reverse items-center justify-between gap-1.5 sm:w-auto sm:flex-col sm:justify-start">
        {r.score != null ? <MatchRing value={r.score} size={44} /> : null}
        <Link href={`/app/jobs/${b.id}/review`} className="press inline-flex items-center gap-1 rounded-full bg-sticky-note-mint px-2.5 py-1 text-[11px] font-medium">
          Review resume <ArrowUpRight aria-hidden="true" className="size-3" />
        </Link>
      </div>
    </li>
  );
}

export function ReviewResultCard({ r }: { r: ReviewResult }) {
  return (
    <div className="rounded-cards border border-forest-ink/15 bg-sticky-note-mint/60 p-4">
      <div className="flex items-center gap-4">
        <MatchRing value={r.fit_score} size={64} label="Resume fit" />
        <div className="min-w-0">
          <p className="flex items-center gap-1.5 text-[12px] font-medium uppercase tracking-wide text-forest-ink/65"><ClipboardCheck aria-hidden="true" className="size-3.5" /> Resume fit</p>
          <p className="truncate font-semibold">{r.outlook} · {r.job.title}</p>
          <p className="truncate text-caption text-forest-ink/70">{r.job.company}</p>
        </div>
      </div>
      {r.missing_required.length > 0 && (
        <p className="mt-3 text-caption"><strong className="font-semibold">Missing required:</strong> {r.missing_required.join(", ")}</p>
      )}
      {r.top_fixes.length > 0 && (
        <ul className="mt-2 flex list-disc flex-col gap-1 pl-5 text-caption">{r.top_fixes.map((f) => <li key={f}>{f}</li>)}</ul>
      )}
      <Link href={`/app/jobs/${r.job.id}/review`} className="press mt-3 inline-flex items-center gap-1 text-caption font-semibold underline underline-offset-4">
        Open the full review <ArrowUpRight aria-hidden="true" className="size-3.5" />
      </Link>
    </div>
  );
}
