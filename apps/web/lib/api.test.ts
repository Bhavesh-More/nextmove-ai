import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch } from "@/lib/api";
import { mockFetch } from "@/tests/helpers";

afterEach(() => vi.unstubAllGlobals());

describe("apiFetch", () => {
  it("returns parsed JSON and sends the demo identity header", async () => {
    window.localStorage.setItem("nextmove.demo_identity", "a@b.co");
    const { calls } = mockFetch({ "GET /api/v1/profile": { headline: "x" } });
    const data = await apiFetch<{ headline: string }>("/api/v1/profile");
    expect(data.headline).toBe("x");
    const headers = new Headers(calls[0].init?.headers);
    expect(headers.get("X-Demo-User")).toBe("a@b.co");
  });

  it("serialises query params, repeating arrays and dropping empty values", async () => {
    const { calls } = mockFetch({ "GET /api/v1/jobs": { items: [] } });
    await apiFetch("/api/v1/jobs", { query: { q: "react", employment_type: ["full_time", "contract"], location: "", page: 2 } });
    const u = calls[0].url;
    expect(u.searchParams.get("q")).toBe("react");
    expect(u.searchParams.getAll("employment_type")).toEqual(["full_time", "contract"]);
    expect(u.searchParams.has("location")).toBe(false);
    expect(u.searchParams.get("page")).toBe("2");
  });

  it("turns the backend error envelope into an ApiError", async () => {
    mockFetch({ "GET /api/v1/jobs/x": { status: 404, body: { error: { code: "not_found", message: "Job not found", request_id: "r1" } } } });
    await expect(apiFetch("/api/v1/jobs/x")).rejects.toMatchObject({ status: 404, code: "not_found", message: "Job not found", requestId: "r1" });
  });

  it("maps network failures to a friendly ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
    const err = (await apiFetch("/api/v1/jobs").catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("network_error");
    expect(err.message).toMatch(/reach the server/i);
  });

  it("handles non-JSON error bodies and 204 responses", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("<html>bad gateway</html>", { status: 502 })));
    await expect(apiFetch("/x")).rejects.toMatchObject({ status: 502, code: "http_error" });
    vi.stubGlobal("fetch", vi.fn(async () => new Response(null, { status: 204 })));
    expect(await apiFetch("/x", { method: "DELETE" })).toBeUndefined();
  });

  it("sends JSON bodies with content-type, and FormData untouched", async () => {
    const { calls } = mockFetch({ "POST /a": { ok: 1 }, "POST /b": { ok: 1 } });
    await apiFetch("/a", { method: "POST", body: { n: 1 } });
    expect(new Headers(calls[0].init?.headers).get("content-type")).toBe("application/json");
    expect(calls[0].init?.body).toBe('{"n":1}');
    const fd = new FormData();
    fd.append("file", new Blob(["x"]), "cv.pdf");
    await apiFetch("/b", { method: "POST", body: fd });
    expect(calls[1].init?.body).toBe(fd);
    expect(new Headers(calls[1].init?.headers).has("content-type")).toBe(false);
  });
});
