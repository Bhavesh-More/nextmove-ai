import { BadgeCheck, FileText, MessageSquare, Search } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Highlight } from "@/components/ui/Highlight";
import { Logo } from "@/components/ui/Logo";
import { MatchRing } from "@/components/ui/MatchRing";
import { Monogram } from "@/components/ui/Monogram";
import { Tag } from "@/components/ui/Tag";

const STEPS = [
  [FileText, "Upload your resume", "We read the PDF and build a profile you can review and edit."],
  [MessageSquare, "Tell the agent what you want", "Roles, places, salary, dealbreakers. It remembers, and shows every tool it used."],
  [Search, "Get jobs with reasons", "Ranked by a fixed formula, with the evidence for each match and what is missing."],
] as const;

export default function Home() {
  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-30">
        <div aria-hidden="true" className="glass absolute inset-0 border-b border-forest-ink/10" />
        <div className="relative mx-auto flex h-14 max-w-[1120px] items-center justify-between px-4 sm:px-6">
          <Logo />
          <nav aria-label="Account"><Button variant="outline" size="sm" href="/login">Log in</Button></nav>
        </div>
      </header>

      <main>
        <section className="mx-auto grid max-w-[1120px] items-center gap-14 px-4 pb-20 pt-16 sm:px-6 sm:pt-24 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <div className="animate-rise">
            <span className="inline-flex items-center gap-1.5 rounded-buttons bg-highlighter-yellow px-2.5 py-1 text-[12px] font-medium">
              <BadgeCheck aria-hidden="true" className="size-3.5" /> Your AI career companion
            </span>
            <h1 className="mt-6 font-display text-[46px] leading-[1.02] tracking-[0.05em] sm:text-[66px]">
              Find the job that fits. Make your <Highlight>next move</Highlight>.
            </h1>
            <p className="mt-6 max-w-[540px] text-body-lg text-forest-ink/85">
              Upload your resume, tell the agent what you want, and get jobs ranked with plain-language reasons: what you match, what you are missing, and what we are unsure about.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-4">
              <Button href="/signup" arrow size="lg">Get started</Button>
              <p className="text-caption text-forest-ink/65">Free to try · sign-in is still being connected</p>
            </div>
          </div>

          {/* Static illustration of the product. Clearly labelled; the numbers are an example, not user data. */}
          <div aria-label="Example match card" role="img" className="relative animate-rise lg:justify-self-end" style={{ animationDelay: "120ms" }}>
            <div className="absolute -inset-4 -z-10 rounded-[28px] bg-sticky-note-blush/60" aria-hidden="true" />
            <Card className="!p-5 shadow-subtle-2 sm:w-[400px]">
              <div className="flex items-start gap-3.5">
                <Monogram name="Northwind Demo Labs" size={44} />
                <div className="min-w-0 flex-1">
                  <p className="text-[17px] font-semibold leading-snug">Backend Engineer Intern</p>
                  <p className="text-caption text-forest-ink/70">Northwind Demo Labs · Pune</p>
                </div>
                <MatchRing value={86} label="Example match" />
              </div>
              <ul className="mt-4 flex flex-col gap-2 text-caption">
                <li className="flex items-center gap-2"><span className="rounded-full bg-sticky-note-mint px-2 py-0.5 text-[12px] font-medium">Confirmed</span> Python, PostgreSQL</li>
                <li className="flex items-center gap-2"><span className="rounded-full bg-highlighter-yellow px-2 py-0.5 text-[12px] font-medium">Unverified</span> Docker (in resume text)</li>
                <li className="flex items-center gap-2"><span className="rounded-full bg-terracotta px-2 py-0.5 text-[12px] font-medium text-cream-paper">Missing</span> Kubernetes</li>
              </ul>
              <div className="mt-4 flex items-center justify-between border-t border-forest-ink/10 pt-3"><Tag tone="mint">Internship</Tag><span className="text-[12px] text-forest-ink/60">Example · not real data</span></div>
            </Card>
          </div>
        </section>

        <section aria-label="How it works" className="mx-auto max-w-[1120px] px-4 pb-24 sm:px-6">
          <h2 className="text-[28px] font-semibold">How it works</h2>
          <ol className="mt-8 grid gap-8 md:grid-cols-3">
            {STEPS.map(([Icon, title, body], i) => (
              <li key={title} className="flex flex-col gap-3">
                <span className="grid size-10 place-items-center rounded-full bg-sticky-note-mint"><Icon aria-hidden="true" className="size-[18px]" /></span>
                <p className="text-[12px] font-semibold uppercase tracking-wide text-forest-ink/60">Step {i + 1}</p>
                <h3 className="text-[20px] font-semibold">{title}</h3>
                <p className="text-body-sm text-forest-ink/80">{body}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="border-t border-forest-ink/10 py-8 text-center text-caption text-forest-ink/65">
        Job listings in this build are fictional demonstration data.
      </footer>
    </div>
  );
}
