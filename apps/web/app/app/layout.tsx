import { Suspense } from "react";
import { AppShell } from "@/components/app/AppShell";
import { LoadingState } from "@/components/ui/State";

export default function AppLayout({ children }: LayoutProps<"/app">) {
  // usePathname() is runtime data under Cache Components, so the shell streams inside a Suspense boundary.
  return (
    <Suspense fallback={<LoadingState label="Loading" />}>
      <AppShell>{children}</AppShell>
    </Suspense>
  );
}
