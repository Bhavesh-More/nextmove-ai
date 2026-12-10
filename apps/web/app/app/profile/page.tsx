import { PageHeader } from "@/components/app/PageHeader";
import { ProfileEditor } from "@/components/profile/ProfileEditor";

export const metadata = { title: "Profile · NextMove AI" };

export default function Page() {
  return (
    <>
      <PageHeader title="Profile" subtitle="What the agent and the matcher know about you. Edit anything." />
      <ProfileEditor />
    </>
  );
}
