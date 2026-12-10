import { PageHeader } from "@/components/app/PageHeader";
import { EvaluationsDashboard } from "@/components/evaluations/EvaluationsDashboard";

export const metadata = { title: "Evaluations · NextMove AI" };

export default function Page() {
  return (
    <>
      <PageHeader title="Evaluations" subtitle="Measured quality of retrieval, ranking and explanations." />
      <EvaluationsDashboard />
    </>
  );
}
