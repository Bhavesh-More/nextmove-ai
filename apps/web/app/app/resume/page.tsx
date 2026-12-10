import { PageHeader } from "@/components/app/PageHeader";
import { ResumeManager } from "@/components/resume/ResumeManager";

export const metadata = { title: "Resume · NextMove AI" };

export default function Page() {
  return (
    <>
      <PageHeader title="Resume" subtitle="Upload a PDF; we extract your skills and experience." />
      <ResumeManager />
    </>
  );
}
