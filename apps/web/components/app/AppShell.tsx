"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { Logo } from "@/components/ui/Logo";
import { Tag } from "@/components/ui/Tag";
import { useAuth } from "@/lib/auth/provider";

const LINKS = [
  ["Dashboard", "/app/dashboard"],
  ["Agent", "/app/agent"],
  ["Jobs", "/app/jobs"],
  ["Saved", "/app/saved"],
  ["Profile", "/app/profile"],
  ["Resume", "/app/resume"],
  ["Evaluations", "/app/evaluations"],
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
    <div className="mx-auto w-full max-w-page px-4 pb-16 sm:px-8">
      <header className="sticky top-3 z-10 mt-3 rounded-nav border border-pencil-gray bg-cream-paper px-3 py-2 shadow-nav-glow">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <Logo href="/app/dashboard" />
          <nav aria-label="Main" className="order-3 flex w-full gap-1 overflow-x-auto md:order-none md:w-auto md:flex-1 md:justify-center md:overflow-visible">
            {LINKS.map(([name, href]) => {
              const active = pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={`whitespace-nowrap rounded-buttons px-3 py-1.5 text-caption font-medium ${active ? "bg-sticky-note-mint" : "hover:bg-whisper-gray"}`}
                >
                  {name}
                </Link>
              );
            })}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden items-center gap-2 text-[12px] xl:flex">
              <Tag tone="yellow" mono>demo identity</Tag>
              <span className="max-w-40 truncate">{identity}</span>
            </span>
            <Button variant="outline" onClick={() => { signOut(); router.replace("/login"); }}>
              Sign out
            </Button>
          </div>
        </div>
      </header>
      <main className="mt-10">{children}</main>
    </div>
  );
}
