import { JobsExplorer } from "@/components/jobs/JobsExplorer";
import { PageHeader } from "@/components/app/PageHeader";

export const metadata = { title: "Jobs · NextMove AI" };

export default function JobsPage() {
  return (
    <>
      <PageHeader title="Find your next move" subtitle="Hybrid keyword + semantic search. Match scores are computed from your profile and preferences." />
      <JobsExplorer />
    </>
  );
}
