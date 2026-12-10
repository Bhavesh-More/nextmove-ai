import { AgentChat } from "@/components/agent/AgentChat";
import { PageHeader } from "@/components/app/PageHeader";

export const metadata = { title: "Agent · NextMove AI" };

export default function AgentPage() {
  return (
    <>
      <PageHeader title="Career agent" subtitle="It uses real tools to search jobs, read your profile and save preferences. Every tool call is shown." />
      <AgentChat />
    </>
  );
}
