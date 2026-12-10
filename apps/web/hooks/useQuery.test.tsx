import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useQuery } from "@/hooks/useQuery";

describe("useQuery", () => {
  it("goes loading -> data", async () => {
    const fetcher = vi.fn(async () => ({ n: 1 }));
    const { result } = renderHook(() => useQuery(fetcher, []));
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.data).toEqual({ n: 1 });
    expect(result.current.error).toBeNull();
  });

  it("captures errors and can refetch", async () => {
    const fetcher = vi.fn().mockRejectedValueOnce(new Error("boom")).mockResolvedValueOnce({ n: 2 });
    const { result } = renderHook(() => useQuery(fetcher, []));
    await waitFor(() => expect(result.current.error?.message).toBe("boom"));
    await act(async () => { await result.current.refetch(); });
    expect(result.current.data).toEqual({ n: 2 });
    expect(result.current.error).toBeNull();
  });

  it("refetches when dependencies change and ignores stale responses", async () => {
    let resolveFirst: (v: string) => void = () => {};
    const fetcher = vi.fn((dep: string) => dep === "a" ? new Promise<string>((r) => { resolveFirst = r; }) : Promise.resolve("B"));
    const { result, rerender } = renderHook(({ dep }) => useQuery(() => fetcher(dep), [dep]), { initialProps: { dep: "a" } });
    rerender({ dep: "b" });
    await waitFor(() => expect(result.current.data).toBe("B"));
    await act(async () => resolveFirst("A"));
    expect(result.current.data).toBe("B");
  });
});
