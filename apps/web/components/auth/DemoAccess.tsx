"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { TextField } from "@/components/ui/Field";
import { DEMO_AUTH_ENABLED } from "@/lib/config";
import { useAuth } from "@/lib/auth/provider";

/** Dev-only shortcut. Hidden unless NEXT_PUBLIC_DEMO_AUTH=true; the API refuses demo identity outside dev. */
export function DemoAccess({ enabled = DEMO_AUTH_ENABLED }: { enabled?: boolean }) {
  const { signInDemo } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("demo@nextmove.dev");
  const [error, setError] = useState<string | null>(null);

  if (!enabled) return null;

  function go() {
    try {
      signInDemo(email);
      router.push("/app/dashboard");
    } catch {
      setError("Enter a valid email address.");
    }
  }

  return (
    <Card tone="teal" className="mt-8 !p-5">
      <p className="font-mono text-[12px] font-medium uppercase tracking-wide">Development only</p>
      <p className="mt-1 text-caption">
        Demo access is a local-development shortcut, not real authentication. It is disabled outside development.
      </p>
      <div className="mt-4">
        <TextField label="Demo email" type="email" value={email} onChange={(e) => { setEmail(e.target.value); setError(null); }} />
        {error && <p role="alert" className="mt-2 text-caption text-terracotta">{error}</p>}
      </div>
      <div className="mt-4">
        <Button variant="primary" full onClick={go}>Continue with demo access</Button>
      </div>
    </Card>
  );
}
