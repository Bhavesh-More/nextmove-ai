import { Card } from "@/components/ui/Card";
import { ScoreBar } from "@/components/ui/ScoreBar";
import type { MatchOut } from "@/types/api";

const KIND_LABEL: Record<string, string> = {
  confirmed: "Confirmed", unverified: "Unverified", missing: "Missing", inferred: "Inferred", excluded: "Excluded",
};
const KIND_STYLE: Record<string, string> = {
  confirmed: "bg-sticky-note-mint", unverified: "bg-highlighter-yellow", missing: "bg-terracotta text-cream-paper",
  inferred: "bg-sticky-note-teal", excluded: "bg-terracotta text-cream-paper",
};

export function MatchBreakdown({ match }: { match: MatchOut }) {
  return (
    <div className="flex flex-col gap-6">
      {match.excluded ? (
        <Card tone="plain" className="border-terracotta">
          <h2 className="text-[20px] font-bold text-terracotta">Excluded by your preferences</h2>
          <ul className="mt-2 list-disc pl-5 text-body-sm">
            {match.exclusion_reasons.map((r) => <li key={r}>{r}</li>)}
          </ul>
        </Card>
      ) : (
        <Card tone="mint" className="flex flex-col gap-3">
          <ScoreBar label="Overall match" value={match.overall_score} emphasis />
          <ScoreBar label="Skills" value={match.skills_score} />
          <ScoreBar label="Experience" value={match.experience_score} />
          <ScoreBar label="Preferences" value={match.preference_score} />
          <p className="text-[12px]">Scores come from a fixed scoring formula over your profile and this listing; no AI model invents them.</p>
        </Card>
      )}
      <section aria-labelledby="why-match">
        <h2 id="why-match" className="text-[20px] font-bold">Why this match</h2>
        <ul className="mt-3 flex flex-col gap-3">
          {match.explanation.map((line, i) => (
            <li key={i} className="rounded-cards border border-pencil-gray p-3">
              <span className={`mr-2 inline-block rounded-full px-2 py-0.5 text-[12px] font-medium ${KIND_STYLE[line.kind] ?? ""}`}>
                {KIND_LABEL[line.kind] ?? line.kind}
              </span>
              <span className="text-body-sm">{line.text}</span>
              <ul className="mt-1 text-[12px] font-mono text-forest-ink/80">
                {line.evidence.map((e) => <li key={e}>↳ {e}</li>)}
              </ul>
            </li>
          ))}
        </ul>
      </section>
      {match.uncertainties.length > 0 && (
        <section aria-labelledby="unsure">
          <h2 id="unsure" className="text-[20px] font-bold">What we&apos;re unsure about</h2>
          <ul className="mt-3 flex flex-col gap-2 text-body-sm">
            {match.uncertainties.map((u) => (
              <li key={u.text} className="rounded-cards bg-whisper-gray p-3">
                {u.text}
                <span className="block font-mono text-[12px]">↳ {u.evidence}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
