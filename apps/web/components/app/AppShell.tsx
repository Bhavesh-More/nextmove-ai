"use client";

import { BarChart3, Bookmark, FileText, LayoutDashboard, Search, Sparkles, User } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { Logo } from "@/components/ui/Logo";
import { useAuth } from "@/lib/auth/provider";
import { AccountMenu } from "./AccountMenu";

const LINKS = [
  ["Dashboard", "/app/dashboard", LayoutDashboard],
  ["Agent", "/app/agent", Sparkles],
  ["Jobs", "/app/jobs", Search],
  ["Saved", "/app/saved", Bookmark],
  ["Resume", "/app/resume", FileText],
  ["Profile", "/app/profile", User],
  ["Evaluations", "/app/evaluations", BarChart3],
] as const;

/** Left rail on desktop, bottom tab bar on phones. Pages that need their own second column (agent history) get a full-bleed area. */
export function AppShell({ children }: { children: ReactNode }) {
  const { identity, ready, signOut } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (ready && !identity) router.replace("/login");
  }, [ready, identity, router]);

  if (!identity) return null;
  const fullBleed = pathname.startsWith("/app/agent");
  const out = () => { signOut(); router.replace("/login"); };

  return (
    <div className="min-h-dvh">
      {/* Phone top bar */}
      <header className="glass sticky top-0 z-30 flex h-12 items-center justify-between border-b border-forest-ink/10 px-4 md:hidden">
        <Logo href="/app/dashboard" />
      </header>
      {/* One account control: top-right on phones, bottom of the rail on desktop. */}
      <div className="fixed right-4 top-1.5 z-40 md:bottom-5 md:left-[24px] md:right-auto md:top-auto">
        <AccountMenu identity={identity} onSignOut={out} />
      </div>

      <nav
        aria-label="Main"
        className="glass fixed inset-x-0 bottom-0 z-30 flex border-t border-forest-ink/10 px-1 pb-[max(env(safe-area-inset-bottom),6px)] pt-1.5 md:inset-y-0 md:left-0 md:right-auto md:w-[84px] md:flex-col md:items-center md:gap-1 md:border-r md:border-t-0 md:px-2 md:py-4"
      >
        <div className="hidden md:mb-4 md:block"><Logo href="/app/dashboard" compact /></div>
        <div className="mx-auto flex w-full max-w-md justify-between md:max-w-none md:flex-col md:gap-1">
          {LINKS.map(([name, href, Icon]) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={`press flex min-w-0 flex-1 flex-col items-center gap-1 rounded-[12px] px-1 py-1 text-[10px] font-medium md:flex-none md:py-2.5 md:text-[11px] ${
                  active ? "text-forest-ink md:bg-sticky-note-mint" : "text-forest-ink/60 hover:text-forest-ink md:hover:bg-forest-ink/[0.05]"
                }`}
              >
                <Icon aria-hidden="true" className={`size-[22px] ${active ? "stroke-[2.25]" : ""}`} />
                <span className="truncate">{name}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      {fullBleed ? (
        <main className="h-[calc(100dvh-48px-64px)] md:ml-[84px] md:h-dvh">{children}</main>
      ) : (
        <main className="px-4 pb-28 pt-8 sm:px-8 md:ml-[84px] md:pb-16 md:pt-12">
          <div className="mx-auto w-full max-w-[1080px]">{children}</div>
        </main>
      )}
    </div>
  );
}
