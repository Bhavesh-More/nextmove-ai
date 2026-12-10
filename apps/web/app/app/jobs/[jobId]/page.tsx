import { Suspense } from "react";
import { JobDetailView } from "@/components/jobs/JobDetailView";
import { LoadingState } from "@/components/ui/State";

async function Loader({ params }: { params: PageProps<"/app/jobs/[jobId]">["params"] }) {
  const { jobId } = await params;
  return <JobDetailView jobId={jobId} />;
}

export default function JobDetailPage(props: PageProps<"/app/jobs/[jobId]">) {
  return (
    <Suspense fallback={<LoadingState label="Loading job" />}>
      <Loader params={props.params} />
    </Suspense>
  );
}
