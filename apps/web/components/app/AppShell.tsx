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
  ["Profile", "/app/profile", User],
  ["Resume", "/app/resume", FileText],
  ["Evaluations", "/app/evaluations", BarChart3],
] as const;

export function AppShell({ children }: { children: ReactNode }) {
  const { identity, ready, signOut } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (ready && !identity) router.replace("/login");
  }, [ready, identity, router]);

  if (!identity) return null;

  return (
    <div className="min-h-dvh pb-24 md:pb-16">
      {/* The material sits on a sibling layer: backdrop-filter on the header itself would trap the fixed mobile tab bar. */}
      <header className="sticky top-0 z-30">
        <div aria-hidden="true" className="glass absolute inset-0 border-b border-forest-ink/10" />
        <div className="relative mx-auto flex h-14 w-full max-w-[1120px] items-center justify-between gap-4 px-4 sm:px-6">
          <Logo href="/app/dashboard" />
          <nav
            aria-label="Main"
            className="glass fixed inset-x-0 bottom-0 z-30 flex border-t border-forest-ink/10 px-1 pb-[max(env(safe-area-inset-bottom),6px)] pt-1.5 md:static md:border-0 md:bg-transparent md:p-0 md:backdrop-blur-none"
          >
            <div className="mx-auto flex w-full max-w-md justify-between md:max-w-none md:justify-center md:gap-1">
              {LINKS.map(([name, href, Icon]) => {
                const active = pathname === href || pathname.startsWith(`${href}/`);
                return (
                  <Link
                    key={href}
                    href={href}
                    aria-current={active ? "page" : undefined}
                    className={`press flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-buttons px-1 py-1 text-[10px] font-medium md:flex-none md:flex-row md:gap-2 md:px-3.5 md:py-2 md:text-caption ${
                      active ? "text-forest-ink md:bg-sticky-note-mint" : "text-forest-ink/60 hover:text-forest-ink md:hover:bg-forest-ink/[0.05]"
                    }`}
                  >
                    <Icon aria-hidden="true" className={`size-[22px] md:size-4 ${active ? "stroke-[2.25]" : ""}`} />
                    <span className="truncate">{name}</span>
                  </Link>
                );
              })}
            </div>
          </nav>
          <AccountMenu identity={identity} onSignOut={() => { signOut(); router.replace("/login"); }} />
        </div>
      </header>
      <main className="mx-auto w-full max-w-[1120px] px-4 pt-8 sm:px-6 sm:pt-12">{children}</main>
    </div>
  );
}
