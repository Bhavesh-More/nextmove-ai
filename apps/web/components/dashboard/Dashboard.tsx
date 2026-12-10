"use client";

import { ArrowUpRight, Bookmark, MessageSquare, Sparkles } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/State";
import { Tag } from "@/components/ui/Tag";
import { useQuery } from "@/hooks/useQuery";
import { useAuth } from "@/lib/auth/provider";
import { agentApi, profileApi, recommendationsApi, savedApi } from "@/services";
import type { ProfileOut } from "@/types/api";

function Section<T>({ q, children, label, height = "h-28", quiet }: { q: { data: T | null; error: Error | null; loading: boolean; refetch: () => Promise<void> }; children: (d: T) => React.ReactNode; label: string; height?: string; quiet?: string }) {
  // `quiet`: small summary tiles show a muted note; the section that owns the data shows the full error + retry.
  if (q.error) return quiet ? <p className="text-caption text-forest-ink/65">{quiet}</p> : <ErrorState error={q.error} onRetry={q.refetch} />;
  if (q.loading && !q.data) return <Skeleton className={height} aria-label={label} />;
  return q.data ? <>{children(q.data)}</> : null;
}

function greeting(): string {
  const h = new Date().getHours();
  return h < 5 ? "Working late" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export function completeness(p: ProfileOut): { pct: number; missing: string[] } {
  const checks: [boolean, string][] = [
    [!!p.headline, "a headline"], [!!p.location, "your location"], [!!p.experience_level, "your experience level"],
    [p.career_interests.length > 0, "career interests"], [p.skills.length > 0, "skills"], [p.experience.length > 0, "experience"],
  ];
  return { pct: Math.round((checks.filter(([ok]) => ok).length / checks.length) * 100), missing: checks.filter(([ok]) => !ok).map(([, n]) => n) };
}

export function Dashboard() {
  const { identity } = useAuth();
  const profile = useQuery(() => profileApi.get(), []);
  const recs = useQuery(() => recommendationsApi.list(5), []);
  const saved = useQuery(() => savedApi.list(), []);
  const threads = useQuery(() => agentApi.threads(), []);

  const gaps = new Map<string, number>();
  for (const r of recs.data?.items ?? []) for (const s of r.match.missing_skills) gaps.set(s, (gaps.get(s) ?? 0) + 1);
  const rankedGaps = [...gaps.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 8);
  const name = (identity ?? "").split("@")[0];

  return (
    <div className="flex flex-col gap-10">
      <div className="animate-rise">
        <p className="text-caption font-medium text-forest-ink/65">{greeting()}{name ? `, ${name}` : ""}</p>
        <h1 className="mt-2 font-display text-[34px] leading-[1.05] tracking-[0.04em] sm:text-[40px]">Your next move</h1>
      </div>

      <section aria-label="Overview" className="grid gap-4 md:grid-cols-3">
        <Card tone="mint" className="flex items-center gap-4 !p-5">
          <Section q={recs} label="Loading top match" height="h-16" quiet="Top match unavailable right now.">
            {(r) => r.items[0] ? (
              <>
                <MatchRing value={r.items[0].match.overall_score} size={64} label="Top match score" />
                <div className="min-w-0">
                  <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/70">Top match</p>
                  <p className="truncate text-body-sm font-semibold">{r.items[0].job.title}</p>
                  <p className="truncate text-caption text-forest-ink/75">{r.items[0].job.company}</p>
                </div>
              </>
            ) : <p className="text-body-sm">Top match appears once you add skills or a resume.</p>}
          </Section>
        </Card>
        <Card className="flex items-center gap-4 !p-5">
          <span className="grid size-12 place-items-center rounded-full bg-whisper-gray"><Bookmark aria-hidden="true" className="size-5" /></span>
          <div>
            <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/70">Saved jobs</p>
            <Section q={saved} label="Loading saved jobs" height="h-8" quiet="–">{(s) => <p className="tnum text-[30px] font-semibold leading-none">{s.items.length}</p>}</Section>
          </div>
          <Link href="/app/saved" className="press ml-auto rounded-full p-2 hover:bg-forest-ink/[0.06]" aria-label="View saved jobs"><ArrowUpRight aria-hidden="true" className="size-5" /></Link>
        </Card>
        <Card className="flex items-center gap-4 !p-5">
          <Section q={profile} label="Loading profile" height="h-16">
            {(p) => {
              const c = completeness(p);
              return (
                <>
                  <MatchRing value={c.pct} size={64} label="Profile completeness" />
                  <div className="min-w-0">
                    <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/70">Profile</p>
                    <p className="text-body-sm font-semibold">{c.pct === 100 ? "Complete" : `${c.pct}% complete`}</p>
                    {c.missing.length > 0 && <p className="truncate text-caption text-forest-ink/75">Add {c.missing[0]}</p>}
                  </div>
                </>
              );
            }}
          </Section>
        </Card>
      </section>

      <div className="grid gap-10 lg:grid-cols-[1.6fr_1fr]">
        <section aria-labelledby="recs" className="min-w-0">
          <div className="mb-4 flex items-end justify-between">
            <h2 id="recs" className="text-[22px] font-semibold">Recommended jobs</h2>
            <Link href="/app/jobs" className="press text-caption underline underline-offset-4">Browse all</Link>
          </div>
          <Section q={recs} label="Loading recommendations" height="h-64">
            {(r) =>
              r.items.length === 0 ? (
                <EmptyState title="No recommendations yet" hint="Add skills or a resume and we will match jobs to you." action={<Button href="/app/resume" size="sm">Upload a resume</Button>} />
              ) : (
                <ul className="divide-y divide-forest-ink/10 overflow-hidden rounded-cards border border-forest-ink/15">
                  {r.items.map((i) => (
                    <li key={i.job.id}>
                      <Link href={`/app/jobs/${i.job.id}`} className="press flex items-center gap-4 px-4 py-3.5 hover:bg-forest-ink/[0.03]">
                        <Monogram name={i.job.company} size={40} />
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-body-sm font-semibold">{i.job.title}</p>
                          <p className="truncate text-caption text-forest-ink/70">{i.job.company}</p>
                        </div>
                        <MatchRing value={i.match.overall_score} size={42} label={`Match for ${i.job.title}`} />
                      </Link>
                    </li>
                  ))}
                </ul>
              )
            }
          </Section>
        </section>

        <div className="flex flex-col gap-8">
          <section aria-labelledby="who">
            <h2 id="who" className="mb-3 text-[22px] font-semibold">About you</h2>
            <Section q={profile} label="Loading profile" height="h-32">
              {(p) =>
                !p.headline && p.skills.length === 0 ? (
                  <Card tone="yellow" className="!p-5">
                    <p className="text-body font-semibold">Complete your profile</p>
                    <p className="mt-1 text-caption">Upload a resume or add your skills so recommendations reflect you.</p>
                    <div className="mt-4 flex gap-2"><Button size="sm" href="/app/resume">Upload resume</Button><Button size="sm" variant="outline" href="/app/profile">Edit profile</Button></div>
                  </Card>
                ) : (
                  <Card className="!p-5">
                    {p.headline ? <p className="text-body font-semibold">{p.headline}</p> : <Link href="/app/profile" className="text-body-sm underline underline-offset-4">Add a headline</Link>}
                    <p className="mt-0.5 text-caption text-forest-ink/70">{[p.location, p.experience_level].filter(Boolean).join(" · ")}</p>
                    <div className="mt-3 flex flex-wrap gap-1.5">{p.career_interests.map((i) => <Tag key={i} tone="mint">{i}</Tag>)}</div>
                    <div className="mt-2 flex flex-wrap gap-1.5">{p.skills.slice(0, 10).map((s) => <Tag key={s.name} mono>{s.name}</Tag>)}</div>
                  </Card>
                )
              }
            </Section>
          </section>

          <section aria-labelledby="gaps">
            <h2 id="gaps" className="text-[22px] font-semibold">Skill gaps</h2>
            <p className="mt-1 text-caption text-forest-ink/70">Required skills most often missing across your top matches.</p>
            {rankedGaps.length === 0 ? <p className="mt-3 text-body-sm text-forest-ink/70">No gaps to show yet.</p> : (
              <ul className="mt-3 flex flex-col gap-1.5">
                {rankedGaps.map(([skill, n]) => (
                  <li key={skill} className="flex items-center justify-between rounded-buttons bg-whisper-gray px-3 py-2 text-body-sm">
                    <span className="font-mono text-[13px]">{skill}</span>
                    <span className="tnum text-caption text-forest-ink/70">{n} {n === 1 ? "job" : "jobs"}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="activity">
            <h2 id="activity" className="text-[22px] font-semibold">Recent agent activity</h2>
            <Section q={threads} label="Loading activity" height="h-16">
              {(t) => t.items.length === 0 ? (
                <p className="mt-3 flex items-center gap-2 text-body-sm text-forest-ink/75"><Sparkles aria-hidden="true" className="size-4 shrink-0" /><span>No agent activity yet. <Link className="underline underline-offset-4" href="/app/agent">Start a conversation</Link>.</span></p>
              ) : (
                <ul className="mt-3 flex flex-col gap-1">
                  {t.items.slice(0, 4).map((x) => (
                    <li key={x.id}><Link className="press flex items-center gap-2.5 rounded-buttons px-2 py-2 text-body-sm hover:bg-forest-ink/[0.05]" href="/app/agent"><MessageSquare aria-hidden="true" className="size-4 shrink-0 text-forest-ink/60" /><span className="truncate">{x.title}</span></Link></li>
                  ))}
                </ul>
              )}
            </Section>
          </section>
        </div>
      </div>
    </div>
  );
}
