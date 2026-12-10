import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { vi } from "vitest";
import { AuthProvider } from "@/lib/auth/provider";

type Handler = unknown | ((init: RequestInit | undefined, url: URL) => unknown);
export type Routes = Record<string, Handler | { status: number; body: unknown }>;

/** Replace global fetch with a route table keyed by "METHOD /path". Unmatched calls fail loudly. */
export function mockFetch(routes: Routes) {
  const calls: { key: string; init?: RequestInit; url: URL }[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input));
    const key = `${(init?.method ?? "GET").toUpperCase()} ${url.pathname}`;
    calls.push({ key, init, url });
    if (!(key in routes)) throw new Error(`Unmocked request: ${key}`);
    let value = routes[key];
    if (typeof value === "function") value = await (value as (i: RequestInit | undefined, u: URL) => unknown)(init, url);
    const res = value as { status?: number; body?: unknown };
    if (res && typeof res === "object" && "status" in res && "body" in res) {
      const nullBody = res.status === 204 || res.status === 304;
      return new Response(nullBody ? null : JSON.stringify(res.body), { status: res.status, headers: { "content-type": "application/json" } });
    }
    return new Response(JSON.stringify(value), { status: 200, headers: { "content-type": "application/json" } });
  });
  vi.stubGlobal("fetch", fn);
  return { fn, calls };
}

export function renderApp(ui: ReactElement, email: string | null = "tester@example.com") {
  if (email) window.localStorage.setItem("nextmove.demo_identity", email);
  return render(<AuthProvider>{ui}</AuthProvider>);
}
