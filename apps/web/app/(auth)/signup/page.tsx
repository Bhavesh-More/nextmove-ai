import { AuthForm } from "@/components/auth/AuthForm";
import { AuthPage } from "@/components/auth/AuthPage";
import { DemoAccess } from "@/components/auth/DemoAccess";

export const metadata = { title: "Sign up · NextMove AI" };

export default function SignupPage() {
  return (
    <AuthPage title="Start your next move" subtitle="Create an account to save your profile, preferences and jobs.">
      <AuthForm mode="signup" />
      <DemoAccess />
    </AuthPage>
  );
}
