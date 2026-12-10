import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { AuthProvider, useAuth } from "@/lib/auth/provider";

const wrapper = ({ children }: { children: ReactNode }) => <AuthProvider>{children}</AuthProvider>;

describe("auth (development demo identity only)", () => {
  it("starts signed out and signs in with a demo email", () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    expect(result.current.identity).toBeNull();
    act(() => result.current.signInDemo("Dev@Example.com"));
    expect(result.current.identity).toBe("dev@example.com");
    expect(window.localStorage.getItem("nextmove.demo_identity")).toBe("dev@example.com");
  });

  it("restores identity from storage and signs out", () => {
    window.localStorage.setItem("nextmove.demo_identity", "x@y.co");
    const { result } = renderHook(() => useAuth(), { wrapper });
    expect(result.current.identity).toBe("x@y.co");
    act(() => result.current.signOut());
    expect(result.current.identity).toBeNull();
    expect(window.localStorage.getItem("nextmove.demo_identity")).toBeNull();
  });

  it("rejects malformed emails", () => {
    const { result } = renderHook(() => useAuth(), { wrapper });
    expect(() => act(() => result.current.signInDemo("not-an-email"))).toThrow();
  });
});
