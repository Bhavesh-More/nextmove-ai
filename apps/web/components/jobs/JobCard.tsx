import { Bookmark, BookmarkCheck, MapPin } from "lucide-react";
import Link from "next/link";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { Tag } from "@/components/ui/Tag";
import type { JobListItem } from "@/types/api";

export const EMPLOYMENT_LABEL: Record<string, string> = {
  full_time: "Full-time", part_time: "Part-time", contract: "Contract", internship: "Internship", temporary: "Temporary", unknown: "Type not listed",
};
const MODE_LABEL: Record<string, string> = { remote: "Remote", hybrid: "Hybrid", onsite: "On-site" };

export function JobCard({ job, saved, busy, onToggleSave }: { job: JobListItem; saved: boolean; busy: boolean; onToggleSave: () => void }) {
  const skills = job.required_skills.slice(0, 3);
  const more = job.required_skills.length - skills.length;
  return (
    <article
      aria-label={job.title}
      className="press group relative flex gap-4 rounded-cards border border-forest-ink/15 bg-cream-paper p-4 transition-[border-color,transform] duration-200 hover:-translate-y-px hover:border-forest-ink/40 active:scale-[0.995] sm:p-5"
    >
      <Monogram name={job.company} />
      <div className="min-w-0 flex-1">
        <h3 className="text-[17px] font-semibold leading-snug">
          {/* stretched link: the whole card is the target, the save button sits above it */}
          <Link href={`/app/jobs/${job.id}`} className="after:absolute after:inset-0 after:content-['']">
            {job.title}
          </Link>
        </h3>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-caption text-forest-ink/70">
          <span>{job.company}</span>
          {job.location_raw && (
            <>
              <span aria-hidden="true">·</span>
              <span className="inline-flex items-center gap-1"><MapPin aria-hidden="true" className="size-3" />{job.location_raw}</span>
            </>
          )}
        </p>
        {job.snippet && <p className="mt-2 line-clamp-2 text-body-sm text-forest-ink/85">{job.snippet}</p>}
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <Tag tone="mint">{EMPLOYMENT_LABEL[job.employment_type] ?? job.employment_type}</Tag>
          {job.work_mode !== "unknown" && <Tag tone="teal">{MODE_LABEL[job.work_mode] ?? job.work_mode}</Tag>}
          {skills.map((s) => <Tag key={s} mono>{s}</Tag>)}
          {more > 0 && <span className="text-[12px] text-forest-ink/60">+{more}</span>}
        </div>
      </div>
      <div className="relative z-10 flex shrink-0 flex-col items-center justify-between gap-3">
        {job.excluded ? (
          <p className="max-w-16 text-center text-[11px] font-semibold leading-tight text-terracotta">Excluded by your preferences</p>
        ) : (
          job.match_score != null && <MatchRing value={job.match_score} label="Match score" />
        )}
        <button
          type="button"
          aria-label={saved ? "Saved" : "Save job"}
          aria-pressed={saved}
          aria-busy={busy || undefined}
          disabled={busy}
          onClick={onToggleSave}
          className="press grid size-9 place-items-center rounded-full text-forest-ink hover:bg-forest-ink/[0.07] disabled:opacity-50"
        >
          {saved ? <BookmarkCheck aria-hidden="true" className="size-[18px] fill-highlighter-yellow" /> : <Bookmark aria-hidden="true" className="size-[18px]" />}
        </button>
      </div>
    </article>
  );
}
