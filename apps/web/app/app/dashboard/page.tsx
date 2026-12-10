import { PageHeader } from "@/components/app/PageHeader";
import { Dashboard } from "@/components/dashboard/Dashboard";

export const metadata = { title: "Dashboard · NextMove AI" };

export default function Page() {
  return (
    <>
      <PageHeader title="Dashboard" subtitle="Your matches, saved jobs and what to work on next." />
      <Dashboard />
    </>
  );
}
