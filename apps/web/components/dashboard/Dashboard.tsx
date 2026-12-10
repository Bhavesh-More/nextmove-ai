"use client";

import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { agentApi, profileApi, recommendationsApi, savedApi } from "@/services";

function Section<T>({ q, children, label }: { q: { data: T | null; error: Error | null; loading: boolean; refetch: () => Promise<void> }; children: (d: T) => React.ReactNode; label: string }) {
  if (q.error) return <ErrorState error={q.error} onRetry={q.refetch} />;
  if (q.loading && !q.data) return <Skeleton className="h-28" aria-label={label} />;
  return q.data ? <>{children(q.data)}</> : null;
}

export function Dashboard() {
  const profile = useQuery(() => profileApi.get(), []);
  const recs = useQuery(() => recommendationsApi.list(5), []);
  const saved = useQuery(() => savedApi.list(), []);
  const threads = useQuery(() => agentApi.threads(), []);

  const gaps = new Map<string, number>();
  for (const r of recs.data?.items ?? []) for (const s of r.match.missing_skills) gaps.set(s, (gaps.get(s) ?? 0) + 1);
  const rankedGaps = [...gaps.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 6);

  return (
    <div className="grid gap-8 lg:grid-cols-3">
      <div className="flex flex-col gap-8 lg:col-span-2">
        <section aria-labelledby="who">
          <h2 id="who" className="sr-only">Candidate summary</h2>
          <Section q={profile} label="Loading profile">
            {(p) =>
              !p.headline && p.skills.length === 0 ? (
                <Card tone="yellow">
                  <p className="text-[20px] font-bold">Complete your profile</p>
                  <p className="mt-1 text-body-sm">Upload a resume or add your skills so recommendations reflect you.</p>
                  <div className="mt-4 flex gap-3"><Button size="sm" href="/app/resume">Upload resume</Button><Button size="sm" variant="outline" href="/app/profile">Edit profile</Button></div>
                </Card>
              ) : (
                <Card tone="plain">
                  <p className="text-[24px] font-bold">{p.headline}</p>
                  <p className="mt-1 text-body-sm">{[p.location, p.experience_level].filter(Boolean).join(" · ")}</p>
                  <div className="mt-3 flex flex-wrap gap-2">{p.career_interests.map((i) => <Tag key={i} tone="mint">{i}</Tag>)}</div>
                  <div className="mt-3 flex flex-wrap gap-2">{p.skills.slice(0, 10).map((s) => <Tag key={s.name} mono>{s.name}</Tag>)}</div>
                </Card>
              )
            }
          </Section>
        </section>

        <section aria-labelledby="recs">
          <div className="mb-3 flex items-end justify-between"><h2 id="recs" className="text-[24px] font-bold">Recommended jobs</h2><Link href="/app/jobs" className="text-caption underline">Browse all</Link></div>
          <Section q={recs} label="Loading recommendations">
            {(r) =>
              r.items.length === 0 ? (
                <EmptyState title="No recommendations yet" hint="Add skills or a resume and we will match jobs to you." />
              ) : (
                <ul className="flex flex-col gap-3">
                  {r.items.map((i) => (
                    <li key={i.job.id} className="rounded-cards border border-forest-ink/80 p-4">
                      <Link href={`/app/jobs/${i.job.id}`} className="text-[18px] font-bold hover:underline">{i.job.title}</Link>
                      <p className="text-caption">{i.job.company}</p>
                      <div className="mt-2"><ScoreBar label="Match" value={i.match.overall_score} /></div>
                    </li>
                  ))}
                </ul>
              )
            }
          </Section>
        </section>
      </div>

      <div className="flex flex-col gap-8">
        <Card tone="mint">
          <h2 className="text-caption font-semibold uppercase">Saved jobs</h2>
          <Section q={saved} label="Loading saved jobs">{(s) => <p className="font-display text-[55px] leading-none">{s.items.length}</p>}</Section>
          <div className="mt-3"><Link href="/app/saved" className="text-caption underline">View saved</Link></div>
        </Card>

        <section aria-labelledby="gaps">
          <h2 id="gaps" className="text-[20px] font-bold">Skill gaps</h2>
          <p className="text-caption">Most common required skills missing across your top matches.</p>
          {rankedGaps.length === 0 ? <p className="mt-2 text-body-sm">No gaps to show yet.</p> : (
            <ul className="mt-3 flex flex-col gap-2">
              {rankedGaps.map(([skill, n]) => <li key={skill} className="flex justify-between rounded-buttons bg-whisper-gray px-3 py-1.5 text-body-sm"><span className="font-mono">{skill}</span><span>{n} {n === 1 ? "job" : "jobs"}</span></li>)}
            </ul>
          )}
        </section>

        <section aria-labelledby="activity">
          <h2 id="activity" className="text-[20px] font-bold">Recent agent activity</h2>
          <Section q={threads} label="Loading activity">
            {(t) => t.items.length === 0 ? <p className="mt-2 text-body-sm">No agent activity yet. <Link className="underline" href="/app/agent">Start a conversation</Link>.</p> : (
              <ul className="mt-3 flex flex-col gap-2">{t.items.slice(0, 4).map((x) => <li key={x.id}><Link className="text-body-sm hover:underline" href="/app/agent">{x.title}</Link></li>)}</ul>
            )}
          </Section>
        </section>
      </div>
    </div>
  );
}
