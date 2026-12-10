import { Check, CircleHelp, CircleMinus, FileSearch, Quote } from "lucide-react";
import type { ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { MatchRing } from "@/components/ui/MatchRing";
import { ScoreBar } from "@/components/ui/ScoreBar";
import type { RequirementFit, ResumeFit } from "@/types/api";

const STATUS: Record<RequirementFit["status"], { label: string; tone: string; icon: ReactNode }> = {
  evidenced: { label: "Shown in a bullet", tone: "bg-sticky-note-mint", icon: <Check aria-hidden="true" className="size-3.5" /> },
  listed: { label: "Listed, no proof", tone: "bg-highlighter-yellow", icon: <CircleHelp aria-hidden="true" className="size-3.5" /> },
  mentioned: { label: "Mentioned only", tone: "bg-sticky-note-teal", icon: <CircleHelp aria-hidden="true" className="size-3.5" /> },
  missing: { label: "Missing", tone: "bg-terracotta text-cream-paper", icon: <CircleMinus aria-hidden="true" className="size-3.5" /> },
};

const BAND_TONE = { strong: "mint", good: "mint", fair: "yellow", low: "blush" } as const;

export function FitSummary({ fit }: { fit: ResumeFit }) {
  return (
    <Card tone={BAND_TONE[fit.outlook.band]} className="!p-6">
      <div className="flex flex-wrap items-center gap-6">
        <MatchRing value={fit.fit_score} size={104} label="Resume fit" />
        <div className="min-w-0 flex-1 basis-64">
          <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/65">Resume fit for this job</p>
          <h2 className="mt-1 text-[26px] font-semibold leading-tight">{fit.outlook.label}</h2>
          <p className="mt-1.5 text-body-sm text-forest-ink/85">{fit.outlook.summary}</p>
        </div>
      </div>
      <div className="mt-6 grid gap-x-10 gap-y-4 border-t border-forest-ink/15 pt-5 md:grid-cols-2">
        {fit.components.map((c) => (
          <div key={c.key}>
            <ScoreBar label={c.label} value={c.score} />
            <p className="mt-1 pl-[7.75rem] text-[12px] leading-snug text-forest-ink/70">{c.detail}</p>
          </div>
        ))}
      </div>
      <p className="mt-5 flex items-start gap-2 text-[12px] text-forest-ink/70">
        <FileSearch aria-hidden="true" className="mt-0.5 size-3.5 shrink-0" />
        <span>{fit.outlook.caveat}</span>
      </p>
    </Card>
  );
}

export function RequirementList({ items, title = "Requirements checked against your resume" }: { items: RequirementFit[]; title?: string }) {
  if (!items.length) return null;
  const order = { missing: 0, listed: 1, mentioned: 2, evidenced: 3 } as const;
  const sorted = [...items].sort((a, b) => Number(b.required) - Number(a.required) || order[a.status] - order[b.status]);
  return (
    <section aria-labelledby="req-check">
      <h2 id="req-check" className="text-[22px] font-semibold">{title}</h2>
      <ul className="mt-4 flex flex-col gap-3">
        {sorted.map((r) => {
          const s = STATUS[r.status];
          return (
            <li key={`${r.skill}-${r.required}`} className="rounded-cards border border-forest-ink/15 p-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-body-sm font-medium">{r.skill}</span>
                <span className="text-[12px] text-forest-ink/60">{r.required ? "required" : "nice to have"}</span>
                <span className={`ml-auto inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[12px] font-medium ${s.tone}`}>{s.icon}{s.label}</span>
              </div>
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-forest-ink/50">In the posting</p>
                  {r.posting_evidence ? (
                    <p className="mt-1 flex gap-1.5 text-caption text-forest-ink/80"><Quote aria-hidden="true" className="mt-0.5 size-3 shrink-0 text-forest-ink/40" />{r.posting_evidence}</p>
                  ) : <p className="mt-1 text-caption text-forest-ink/55">Listed as a skill; no sentence to quote.</p>}
                </div>
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-forest-ink/50">In your resume</p>
                  {r.resume_evidence.length ? (
                    <ul className="mt-1 flex flex-col gap-1">{r.resume_evidence.map((e) => <li key={e} className="flex gap-1.5 text-caption text-forest-ink/80"><Quote aria-hidden="true" className="mt-0.5 size-3 shrink-0 text-forest-ink/40" />{e}</li>)}</ul>
                  ) : <p className="mt-1 text-caption text-terracotta">Nothing found.</p>}
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

const PRIORITY = { high: ["Do first", "bg-terracotta text-cream-paper"], medium: ["Next", "bg-highlighter-yellow"], low: ["Nice to do", "bg-whisper-gray"] } as const;

export function RecommendationList({ fit }: { fit: ResumeFit }) {
  return (
    <section aria-labelledby="what-to-change">
      <h2 id="what-to-change" className="text-[22px] font-semibold">What to change</h2>
      {fit.recommendations.length === 0 ? (
        <p className="mt-3 text-body-sm text-forest-ink/75">No changes needed for the requirements we can check. Review the evidence above before you apply.</p>
      ) : (
        <ol className="mt-4 flex flex-col gap-3">
          {fit.recommendations.map((r, i) => (
            <li key={i} className="rounded-cards border border-forest-ink/15 p-4">
              <div className="flex items-start gap-3">
                <span className={`mt-0.5 shrink-0 rounded-full px-2.5 py-0.5 text-[12px] font-medium ${PRIORITY[r.priority][1]}`}>{PRIORITY[r.priority][0]}</span>
                <div className="min-w-0">
                  <p className="text-body-sm font-medium">{r.action}</p>
                  <p className="mt-1 text-caption text-forest-ink/70">{r.why}</p>
                  {r.evidence.length > 0 && <ul className="mt-2 flex flex-col gap-0.5 font-mono text-[12px] text-forest-ink/70">{r.evidence.map((e) => <li key={e}>↳ {e}</li>)}</ul>}
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

export function StrengthsAndGaps({ fit }: { fit: ResumeFit }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card tone="mint" className="!p-5">
        <h2 className="text-[18px] font-semibold">What is working</h2>
        {fit.strengths.length ? <ul className="mt-3 flex flex-col gap-2 text-body-sm">{fit.strengths.map((s) => <li key={s} className="flex gap-2"><Check aria-hidden="true" className="mt-1 size-3.5 shrink-0" />{s}</li>)}</ul> : <p className="mt-3 text-body-sm text-forest-ink/75">Nothing stands out yet.</p>}
      </Card>
      <Card tone="plain" className="!p-5">
        <h2 className="text-[18px] font-semibold">What is holding it back</h2>
        {fit.shortcomings.length ? <ul className="mt-3 flex flex-col gap-2 text-body-sm">{fit.shortcomings.map((s) => <li key={s} className="flex gap-2"><CircleMinus aria-hidden="true" className="mt-1 size-3.5 shrink-0 text-terracotta" />{s}</li>)}</ul> : <p className="mt-3 text-body-sm text-forest-ink/75">No shortcomings found for what we can check.</p>}
      </Card>
    </div>
  );
}
