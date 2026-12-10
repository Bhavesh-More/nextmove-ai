"use client";

import { createContext, useCallback, useContext, useMemo, useSyncExternalStore, type ReactNode } from "react";
import { IDENTITY_STORAGE_KEY } from "@/lib/config";

/**
 * Auth boundary. Today only a development demo identity exists (an email sent as X-Demo-User).
 * A real provider (OIDC, Clerk, ...) should implement this same interface and replace DemoAuthProvider;
 * the rest of the app only talks to `useAuth()`.
 */
export interface AuthState {
  identity: string | null;
  ready: boolean;
  signInDemo(email: string): void;
  signOut(): void;
}

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const AuthContext = createContext<AuthState | null>(null);

// Tiny external store so server render (signed out) and hydration agree, with no setState-in-effect.
let memoryIdentity: string | null = null;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach((l) => l());

function read(): string | null {
  try {
    return window.localStorage.getItem(IDENTITY_STORAGE_KEY) ?? memoryIdentity;
  } catch {
    return memoryIdentity;
  }
}
function subscribe(cb: () => void) {
  listeners.add(cb);
  window.addEventListener("storage", cb);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", cb);
  };
}
const noopSubscribe = () => () => undefined;

export function AuthProvider({ children }: { children: ReactNode }) {
  const identity = useSyncExternalStore(subscribe, read, () => null);
  const ready = useSyncExternalStore(noopSubscribe, () => true, () => false);

  const signInDemo = useCallback((email: string) => {
    const clean = email.trim().toLowerCase();
    if (!EMAIL.test(clean)) throw new Error("Enter a valid email address");
    memoryIdentity = clean;
    try {
      window.localStorage.setItem(IDENTITY_STORAGE_KEY, clean);
    } catch {
      /* storage unavailable: identity lives for this page session only */
    }
    notify();
  }, []);

  const signOut = useCallback(() => {
    memoryIdentity = null;
    try {
      window.localStorage.removeItem(IDENTITY_STORAGE_KEY);
    } catch {
      /* ignore */
    }
    notify();
  }, []);

  const value = useMemo(() => ({ identity, ready, signInDemo, signOut }), [identity, ready, signInDemo, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
