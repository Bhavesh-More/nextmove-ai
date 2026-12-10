"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/Button";
import { TextField } from "@/components/ui/Field";

const login = z.object({
  email: z.string().min(1, "Email is required").email("Enter a valid email"),
  password: z.string().min(1, "Password is required"),
});
const signup = login.extend({
  name: z.string().min(1, "Name is required"),
  password: z.string().min(8, "Use at least 8 characters"),
});

type Values = { name?: string; email: string; password: string };

/**
 * PLACEHOLDER form. Authentication is not integrated yet: nothing is sent to the backend, no credential is stored.
 * Replace the onSubmit body with the real provider call when it is chosen.
 */
export function AuthForm({ mode }: { mode: "login" | "signup" }) {
  const [submitted, setSubmitted] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Values>({ resolver: zodResolver(mode === "login" ? login : signup) });
  const isLogin = mode === "login";

  return (
    <div>
      <p role="note" className="rounded-cards bg-highlighter-yellow/70 p-3.5 text-caption">
        Authentication is not connected yet. This screen shows the final layout only; nothing you type here is sent or saved.
      </p>
      <form
        noValidate
        className="mt-6 flex flex-col gap-4"
        onSubmit={handleSubmit(() => setSubmitted(true))}
      >
        {!isLogin && <TextField label="Name" autoComplete="name" error={errors.name?.message} {...register("name")} />}
        <TextField label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register("email")} />
        <TextField label="Password" type="password" autoComplete={isLogin ? "current-password" : "new-password"} error={errors.password?.message} {...register("password")} />
        <Button type="submit" arrow full>{isLogin ? "Log in" : "Create account"}</Button>
        {submitted && (
          <p role="status" className="text-caption text-forest-ink/80">
            Authentication integration is pending, so no account action was taken. Use development demo access below if it is enabled.
          </p>
        )}
      </form>
      <p className="mt-6 text-center text-body-sm">
        {isLogin ? (
          <>New here? <Link className="font-semibold underline underline-offset-4" href="/signup">Sign up</Link></>
        ) : (
          <>Already have an account? <Link className="font-semibold underline underline-offset-4" href="/login">Log in</Link></>
        )}
      </p>
    </div>
  );
}
