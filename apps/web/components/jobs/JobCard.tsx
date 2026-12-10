import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { Tag } from "@/components/ui/Tag";
import type { JobListItem } from "@/types/api";

export const EMPLOYMENT_LABEL: Record<string, string> = {
  full_time: "Full-time", part_time: "Part-time", contract: "Contract", internship: "Internship", temporary: "Temporary", unknown: "Type not listed",
};

export function JobCard({ job, saved, busy, onToggleSave }: { job: JobListItem; saved: boolean; busy: boolean; onToggleSave: () => void }) {
  return (
    <Card tone="plain" role="article" aria-label={job.title} className="flex flex-col gap-3">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-[20px] font-bold leading-tight">
            <Link href={`/app/jobs/${job.id}`} className="underline-offset-4 hover:underline">{job.title}</Link>
          </h3>
          <p className="text-body-sm">{job.company} · {job.location_raw ?? "Location not listed"}</p>
        </div>
        <Button
          variant="outline"
          aria-pressed={saved}
          loading={busy}
          onClick={onToggleSave}
        >
          {saved ? "Saved" : "Save job"}
        </Button>
      </div>
      <p className="text-body-sm">{job.snippet}</p>
      <div className="flex flex-wrap gap-2">
        {job.is_demo && <Tag tone="yellow" mono>demo listing</Tag>}
        <Tag tone="mint">{EMPLOYMENT_LABEL[job.employment_type] ?? job.employment_type}</Tag>
        {job.work_mode !== "unknown" && <Tag tone="teal">{job.work_mode}</Tag>}
        {job.required_skills.slice(0, 5).map((s) => <Tag key={s} mono>{s}</Tag>)}
      </div>
      {job.excluded ? (
        <p className="text-caption font-semibold text-terracotta">Excluded by your preferences</p>
      ) : (
        job.match_score != null && <ScoreBar label="Match score" value={job.match_score} emphasis />
      )}
    </Card>
  );
}
