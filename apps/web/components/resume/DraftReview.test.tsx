import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DraftReview } from "@/components/resume/DraftReview";
import { draft } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

describe("DraftReview", () => {
  it("shows before and after with the supporting evidence", async () => {
    mockFetch({ "GET /api/v1/drafts/d1": draft() });
    renderApp(<DraftReview draftId="d1" />);
    const change = await screen.findByRole("article", { name: /backend intern at acme labs/i });
    expect(within(change).getByText("Built REST endpoints with FastAPI and PostgreSQL")).toBeInTheDocument();
    expect(within(change).getByText("Developed REST endpoints using FastAPI and PostgreSQL")).toBeInTheDocument();
    expect(within(change).getByText(/before/i)).toBeInTheDocument();
    expect(within(change).getByText(/after/i)).toBeInTheDocument();
    expect(within(change).getByText(/resume\.experience: backend intern at acme labs/i)).toBeInTheDocument();
  });

  it("reports skill coverage honestly and warns against claiming missing skills", async () => {
    mockFetch({ "GET /api/v1/drafts/d1": draft() });
    renderApp(<DraftReview draftId="d1" />);
    expect(await screen.findByText("kubernetes")).toBeInTheDocument();
    expect(screen.getByText(/only add them if you genuinely have them/i)).toBeInTheDocument();
    expect(screen.getByText(/1 suggestion was discarded/i)).toBeInTheDocument();
  });

  it("accepts and rejects individual changes through the API", async () => {
    const { calls } = mockFetch({
      "GET /api/v1/drafts/d1": draft(),
      "PATCH /api/v1/drafts/d1/changes/c1": { id: "c1", decision: "accepted" },
    });
    renderApp(<DraftReview draftId="d1" />);
    const change = await screen.findByRole("article", { name: /backend intern/i });
    await userEvent.click(within(change).getByRole("button", { name: /accept/i }));
    await waitFor(() => expect(within(change).getByText(/accepted/i)).toBeInTheDocument());
    expect(JSON.parse(String(calls.find((c) => c.key === "PATCH /api/v1/drafts/d1/changes/c1")!.init!.body))).toEqual({ decision: "accepted" });
  });

  it("says when AI rewriting was unavailable and offers no fake changes", async () => {
    mockFetch({ "GET /api/v1/drafts/d1": draft({ llm_used: false, changes: [], rejected_claims: [], notes: ["AI rewriting is unavailable right now; showing skill coverage only."] }) });
    renderApp(<DraftReview draftId="d1" />);
    expect(await screen.findByText(/ai rewriting is unavailable/i)).toBeInTheDocument();
    expect(screen.queryByRole("article")).not.toBeInTheDocument();
    expect(screen.getByText(/no suggested changes/i)).toBeInTheDocument();
  });

  it("exports only through the API (approved changes applied server-side)", async () => {
    const createUrl = vi.fn(() => "blob:x");
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: createUrl, revokeObjectURL: vi.fn() }));
    const { calls } = mockFetch({ "GET /api/v1/drafts/d1": draft(), "GET /api/v1/drafts/d1/export": () => ({ status: 200, body: "resume text" }) });
    renderApp(<DraftReview draftId="d1" />);
    await userEvent.click(await screen.findByRole("button", { name: /export markdown/i }));
    await waitFor(() => expect(calls.some((c) => c.key === "GET /api/v1/drafts/d1/export" && c.url.searchParams.get("format") === "md")).toBe(true));
    await waitFor(() => expect(createUrl).toHaveBeenCalled());
  });

  it("shows an error when the draft cannot be loaded", async () => {
    mockFetch({ "GET /api/v1/drafts/d1": { status: 404, body: { error: { code: "not_found", message: "Draft not found" } } } });
    renderApp(<DraftReview draftId="d1" />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/draft not found/i);
  });
});

describe("DraftReview with job context", () => {
  it("shows the target job, requirement evidence from the resume and a progress count", async () => {
    const { fit } = await import("@/tests/fixtures");
    mockFetch({
      "GET /api/v1/drafts/d1": draft(),
      "GET /api/v1/jobs/j1": { id: "j1", title: "Platform Engineer", company: "Acme", location_raw: "Remote", is_demo: false, url: "https://remotive.com/x", required_skills: ["python", "kubernetes"] },
      "GET /api/v1/jobs/j1/resume-fit": fit(),
    });
    renderApp(<DraftReview draftId="d1" />);
    const target = await screen.findByRole("region", { name: /target job/i });
    expect(within(target).getByRole("link", { name: "Platform Engineer" })).toHaveAttribute("href", "/app/jobs/j1");
    expect(within(target).getByText("live posting")).toBeInTheDocument();
    expect(await screen.findByRole("region", { name: /job requirements vs your resume/i })).toBeInTheDocument();
    expect(screen.getByText(/0 of 1 reviewed/i)).toBeInTheDocument();
  });
});
