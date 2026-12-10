import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Highlight } from "@/components/ui/Highlight";
import { Logo } from "@/components/ui/Logo";

export default function Home() {
  return (
    <div className="mx-auto w-full max-w-page px-4 pb-24 sm:px-8">
      <header className="mt-3 flex items-center justify-between rounded-nav border border-pencil-gray bg-cream-paper px-4 py-2 shadow-nav-glow">
        <Logo />
        <nav className="flex items-center gap-2" aria-label="Account">
          <Button variant="outline" href="/login">Log in</Button>
        </nav>
      </header>

      <main>
        <section className="mx-auto mt-20 flex max-w-3xl flex-col items-center text-center">
          <span className="inline-flex items-center gap-1 rounded-buttons bg-highlighter-yellow px-2 py-1 text-[12px] font-medium">✦ Your AI career companion</span>
          <h1 className="mt-6 font-display text-[44px] leading-none tracking-[0.05em] sm:text-[66px]">
            Find the job that fits. Make your <Highlight>next move</Highlight>.
          </h1>
          <p className="mt-6 max-w-[600px] text-body-lg">
            Upload your resume, tell the agent what you want, and get jobs ranked with plain-language reasons: what you match, what you are missing, and what we are unsure about.
          </p>
          <div className="mt-10"><Button href="/signup" arrow>Get started</Button></div>
          <p className="mt-3 text-caption text-forest-ink/70">Free to try. Authentication is still being connected.</p>
        </section>

        <section className="mt-24 grid gap-6 md:grid-cols-3" aria-label="What it does">
          <Card tone="mint">
            <h2 className="text-[24px] font-semibold">Resume intelligence</h2>
            <p className="mt-2 text-body-sm">We read your PDF resume and build a profile you can review and edit.</p>
          </Card>
          <Card tone="plain">
            <h2 className="text-[24px] font-semibold">Matches you can audit</h2>
            <p className="mt-2 text-body-sm">Every match score comes from a fixed formula with cited evidence. Unverified skills are flagged, not assumed.</p>
          </Card>
          <Card tone="blush">
            <h2 className="text-[24px] font-semibold">An agent that remembers</h2>
            <p className="mt-2 text-body-sm">The career agent searches jobs, saves your preferences and shows every tool it used.</p>
          </Card>
        </section>

        <p className="mt-16 text-center text-caption">
          Job listings in this build are fictional demonstration data.
        </p>
      </main>
    </div>
  );
}
