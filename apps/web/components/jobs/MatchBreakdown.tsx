import { Check, CircleHelp, CircleMinus, Info, ShieldAlert } from "lucide-react";
import type { ReactNode } from "react";
import { Card } from "@/components/ui/Card";
import { MatchRing } from "@/components/ui/MatchRing";
import { ScoreBar } from "@/components/ui/ScoreBar";
import type { MatchOut } from "@/types/api";

const KIND: Record<string, { label: string; icon: ReactNode; tone: string }> = {
  confirmed: { label: "Confirmed", icon: <Check aria-hidden="true" className="size-3.5" />, tone: "bg-sticky-note-mint" },
  unverified: { label: "Unverified", icon: <CircleHelp aria-hidden="true" className="size-3.5" />, tone: "bg-highlighter-yellow" },
  missing: { label: "Missing", icon: <CircleMinus aria-hidden="true" className="size-3.5" />, tone: "bg-terracotta text-cream-paper" },
  inferred: { label: "Inferred", icon: <Info aria-hidden="true" className="size-3.5" />, tone: "bg-sticky-note-teal" },
  excluded: { label: "Excluded", icon: <ShieldAlert aria-hidden="true" className="size-3.5" />, tone: "bg-terracotta text-cream-paper" },
};

function verdict(score: number): string {
  return score >= 75 ? "Strong match" : score >= 55 ? "Good match" : score >= 35 ? "Partial match" : "Limited match";
}

export function MatchBreakdown({ match }: { match: MatchOut }) {
  return (
    <div className="flex flex-col gap-8">
      {match.excluded ? (
        <Card tone="plain" className="!border-terracotta">
          <h2 className="text-[20px] font-semibold text-terracotta">Excluded by your preferences</h2>
          <ul className="mt-2 list-disc pl-5 text-body-sm">{match.exclusion_reasons.map((r) => <li key={r}>{r}</li>)}</ul>
        </Card>
      ) : (
        <Card tone="mint" className="!p-5">
          <div className="flex items-center gap-5">
            <MatchRing value={match.overall_score} size={88} label="Overall match" />
            <div>
              <p className="text-[20px] font-semibold leading-tight">{verdict(match.overall_score)}</p>
              <p className="mt-1 text-caption text-forest-ink/75">Computed from your profile and this listing.</p>
            </div>
          </div>
          <div className="mt-5 flex flex-col gap-3 border-t border-forest-ink/15 pt-4">
            <ScoreBar label="Skills" value={match.skills_score} />
            <ScoreBar label="Experience" value={match.experience_score} />
            <ScoreBar label="Preferences" value={match.preference_score} />
          </div>
          <p className="mt-4 text-[12px] text-forest-ink/65">A fixed formula produces these scores; no AI model invents them.</p>
        </Card>
      )}

      <section aria-labelledby="why-match">
        <h2 id="why-match" className="text-[20px] font-semibold">Why this match</h2>
        <ul className="mt-3 flex flex-col gap-2">
          {match.explanation.map((line, i) => {
            const k = KIND[line.kind] ?? KIND.inferred;
            return (
              <li key={i} className="rounded-cards border border-forest-ink/12 p-3.5">
                <div className="flex items-start gap-2.5">
                  <span className={`mt-0.5 inline-flex shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-[12px] font-medium ${k.tone}`}>
                    {k.icon}
                    <span>{k.label}</span>
                  </span>
                  <p className="text-body-sm">{line.text}</p>
                </div>
                <details className="group mt-2 pl-0.5">
                  <summary className="press cursor-pointer list-none text-[12px] text-forest-ink/65 underline-offset-4 hover:underline [&::-webkit-details-marker]:hidden">Show evidence</summary>
                  <ul className="mt-1.5 flex flex-col gap-0.5 font-mono text-[12px] text-forest-ink/80">
                    {line.evidence.map((e) => <li key={e}>↳ {e}</li>)}
                  </ul>
                </details>
              </li>
            );
          })}
        </ul>
      </section>

      {match.uncertainties.length > 0 && (
        <section aria-labelledby="unsure">
          <h2 id="unsure" className="text-[20px] font-semibold">What we&apos;re unsure about</h2>
          <ul className="mt-3 flex flex-col gap-2 text-body-sm">
            {match.uncertainties.map((u) => (
              <li key={u.text} className="rounded-cards bg-whisper-gray p-3.5">
                {u.text}
                <span className="mt-1 block font-mono text-[12px] text-forest-ink/70">↳ {u.evidence}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
