import { Suspense } from "react";
import { ResumeReviewView } from "@/components/resume/ResumeReviewView";
import { LoadingState } from "@/components/ui/State";

async function Loader({ params }: { params: PageProps<"/app/jobs/[jobId]/review">["params"] }) {
  const { jobId } = await params;
  return <ResumeReviewView jobId={jobId} />;
}

export default function ResumeReviewPage(props: PageProps<"/app/jobs/[jobId]/review">) {
  return (
    <Suspense fallback={<LoadingState label="Loading review" />}>
      <Loader params={props.params} />
    </Suspense>
  );
}
