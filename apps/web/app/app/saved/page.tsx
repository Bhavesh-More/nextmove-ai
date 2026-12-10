import { PageHeader } from "@/components/app/PageHeader";
import { SavedJobsView } from "@/components/saved/SavedJobsView";

export const metadata = { title: "Saved jobs · NextMove AI" };

export default function Page() {
  return (
    <>
      <PageHeader title="Saved jobs" subtitle="Track the jobs you care about." />
      <SavedJobsView />
    </>
  );
}
