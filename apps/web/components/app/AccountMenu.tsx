"use client";

import { LogOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Tag } from "@/components/ui/Tag";

/** Avatar button + popover. Closes on outside press and Escape; focus returns to the trigger. */
export function AccountMenu({ identity, onSignOut }: { identity: string; onSignOut: () => void }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const down = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { setOpen(false); trigger.current?.focus(); } };
    document.addEventListener("pointerdown", down);
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("pointerdown", down); document.removeEventListener("keydown", key); };
  }, [open]);

  const initials = identity.slice(0, 2).toUpperCase();
  return (
    <div ref={root} className="relative">
      <button
        ref={trigger}
        type="button"
        aria-label="Account menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        className="press grid size-9 place-items-center rounded-full bg-forest-ink text-[12px] font-semibold text-cream-paper"
      >
        {initials}
      </button>
      {open && (
        <div role="menu" className="glass absolute right-0 top-11 z-40 w-64 origin-top-right animate-fade rounded-cards border border-forest-ink/15 p-3 shadow-subtle-2 md:bottom-0 md:left-12 md:right-auto md:top-auto md:origin-bottom-left">
          <p className="truncate text-caption font-medium">{identity}</p>
          <div className="mt-1.5"><Tag tone="yellow" mono>demo identity</Tag></div>
          <p className="mt-2 text-[12px] text-forest-ink/65">Development-only access. Real sign-in is not connected yet.</p>
          <button
            type="button"
            role="menuitem"
            onClick={onSignOut}
            className="press mt-3 flex w-full items-center gap-2 rounded-buttons px-2.5 py-2 text-left text-caption font-medium hover:bg-forest-ink/[0.06]"
          >
            <LogOut aria-hidden="true" className="size-4" /> Sign out
          </button>
        </div>
      )}
    </div>
  );
}
