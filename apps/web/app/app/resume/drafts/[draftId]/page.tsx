import { Suspense } from "react";
import { PageHeader } from "@/components/app/PageHeader";
import { DraftReview } from "@/components/resume/DraftReview";
import { LoadingState } from "@/components/ui/State";

async function Loader({ params }: { params: PageProps<"/app/resume/drafts/[draftId]">["params"] }) {
  const { draftId } = await params;
  return <DraftReview draftId={draftId} />;
}

export default function DraftPage(props: PageProps<"/app/resume/drafts/[draftId]">) {
  return (
    <>
      <PageHeader title="Review tailored resume" subtitle="Accept or reject each suggestion. Nothing changes your original resume." />
      <Suspense fallback={<LoadingState label="Loading draft" />}>
        <Loader params={props.params} />
      </Suspense>
    </>
  );
}
