import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { routerMock } from "@/vitest.setup";
import { JobDetailView } from "@/components/jobs/JobDetailView";
import { job, match } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const J = { ...job(), description: "[DEMONSTRATION LISTING - fictional job, not a real opening]\nRequirements\n- Python\n<script>alert(1)</script>" };
const id = J.id;
const base = () => ({
  [`GET /api/v1/jobs/${id}`]: J,
  [`GET /api/v1/jobs/${id}/match`]: match(),
  "GET /api/v1/saved-jobs": { items: [] },
  "GET /api/v1/resumes": { items: [{ id: "r1", filename: "cv.pdf", status: "parsed", error: null, size_bytes: 10, fact_count: 3, created_at: "2026-01-01T00:00:00Z" }] },
});

describe("JobDetailView", () => {
  it("renders the job, labels demo data and shows the description as inert text", async () => {
    mockFetch(base());
    const { container } = renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByRole("heading", { name: /backend engineer/i, level: 1 })).toBeInTheDocument();
    expect(screen.getByText(/demo listing/i)).toBeInTheDocument();
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument(); // shown literally, never executed
    expect(screen.getByText(/fictional job, not a real opening/i)).toBeInTheDocument(); // banner rendered as a notice
    expect(screen.getByRole("heading", { name: /^requirements$/i, level: 3 })).toBeInTheDocument(); // description is structured
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByRole("heading", { name: /requirements/i, level: 2 })).toBeInTheDocument();
  });

  it("shows the match breakdown with evidence, separating confirmed, unverified and missing", async () => {
    mockFetch(base());
    renderApp(<JobDetailView jobId={id} />);
    const overall = await screen.findByRole("meter", { name: /overall match/i });
    expect(overall).toHaveAttribute("aria-valuenow", "82");
    for (const label of [/skills/i, /experience/i, /preferences/i]) {
      expect(screen.getByRole("meter", { name: label })).toBeInTheDocument();
    }
    const section = screen.getByRole("region", { name: /why this match/i });
    expect(within(section).getByText(/^confirmed$/i)).toBeInTheDocument();
    expect(within(section).getByText(/^unverified$/i)).toBeInTheDocument();
    expect(within(section).getByText(/^missing$/i)).toBeInTheDocument();
    expect(within(section).getByText(/profile\.skills \+ job\.required_skills: python/)).toBeInTheDocument(); // evidence visible
    expect(within(section).getByText(/not a confirmed skill/i)).toBeInTheDocument();
    const unsure = screen.getByRole("region", { name: /what we.re unsure about/i });
    expect(within(unsure).getByText(/not listed as a skill/i)).toBeInTheDocument();
  });

  it("describes entry-level experience in words, not 0–0 years", async () => {
    mockFetch({ ...base(), [`GET /api/v1/jobs/${id}`]: { ...J, experience_min_years: 0, experience_max_years: 0 } });
    renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByText(/entry level/i)).toBeInTheDocument();
    expect(screen.queryByText(/0–0/)).not.toBeInTheDocument();
  });

  it("explains exclusions instead of a score", async () => {
    mockFetch({ ...base(), [`GET /api/v1/jobs/${id}/match`]: match({ excluded: true, overall_score: 0, exclusion_reasons: ["Excluded company: Northwind Demo Labs"] }) });
    renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByText(/excluded company: northwind demo labs/i)).toBeInTheDocument();
    expect(screen.queryByRole("meter", { name: /overall match/i })).not.toBeInTheDocument();
  });

  it("keeps the job visible when only the match call fails", async () => {
    mockFetch({ ...base(), [`GET /api/v1/jobs/${id}/match`]: { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } });
    renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByRole("heading", { name: /backend engineer/i })).toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
  });

  it("shows a not-found error for an unknown job", async () => {
    mockFetch({ [`GET /api/v1/jobs/${id}`]: { status: 404, body: { error: { code: "not_found", message: "Job not found" } } }, [`GET /api/v1/jobs/${id}/match`]: { status: 404, body: { error: { code: "not_found", message: "Job not found" } } }, "GET /api/v1/saved-jobs": { items: [] }, "GET /api/v1/resumes": { items: [] } });
    renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/job not found/i);
  });

  it("saves the job", async () => {
    const { calls } = mockFetch({ ...base(), [`POST /api/v1/jobs/${id}/save`]: { job_id: id, status: "saved", saved_at: "x" } });
    renderApp(<JobDetailView jobId={id} />);
    await userEvent.click(await screen.findByRole("button", { name: /save job/i }));
    expect(await screen.findByRole("button", { name: /^saved$/i })).toBeInTheDocument();
    expect(calls.some((c) => c.key === `POST /api/v1/jobs/${id}/save`)).toBe(true);
  });

  it("creates a tailoring draft from the chosen resume and opens the review page", async () => {
    const { calls } = mockFetch({ ...base(), "POST /api/v1/resumes/r1/tailor": { id: "d1" } });
    renderApp(<JobDetailView jobId={id} />);
    await userEvent.click(await screen.findByRole("button", { name: /tailor my resume/i }));
    await waitFor(() => expect(routerMock.push).toHaveBeenCalledWith("/app/resume/drafts/d1"));
    expect(JSON.parse(String(calls.find((c) => c.key === "POST /api/v1/resumes/r1/tailor")!.init!.body))).toEqual({ job_id: id });
  });

  it("asks the user to upload a parsed resume first when none exists", async () => {
    mockFetch({ ...base(), "GET /api/v1/resumes": { items: [] } });
    renderApp(<JobDetailView jobId={id} />);
    expect(await screen.findByText(/upload a resume/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /tailor my resume/i })).not.toBeInTheDocument();
  });
});
