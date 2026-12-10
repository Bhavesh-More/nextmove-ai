import { AuthForm } from "@/components/auth/AuthForm";
import { AuthPage } from "@/components/auth/AuthPage";
import { DemoAccess } from "@/components/auth/DemoAccess";

export const metadata = { title: "Log in · NextMove AI" };

export default function LoginPage() {
  return (
    <AuthPage title="Welcome back" subtitle="Log in to pick up your job search where you left off.">
      <AuthForm mode="login" />
      <DemoAccess />
    </AuthPage>
  );
}
