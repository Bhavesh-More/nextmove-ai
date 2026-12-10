import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ResumeReviewView } from "@/components/resume/ResumeReviewView";
import { routerMock } from "@/vitest.setup";
import { fit } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const JOB = { id: "j1", title: "Platform Engineer", company: "Acme", location_raw: "Remote", is_demo: false, url: "https://remotive.com/x/1", required_skills: ["python"], preferred_skills: [], work_mode: "remote", employment_type: "full_time", description: "d", experience_min_years: 3, experience_max_years: null, seniority: null, posted_at: null, salary_min: null, salary_max: null, salary_currency: null, city: null, country: null, snippet: "" };

describe("ResumeReviewView", () => {
  it("shows the fit score, the honest caveat, per-requirement evidence and prioritised changes", async () => {
    mockFetch({ "GET /api/v1/jobs/j1": JOB, "GET /api/v1/jobs/j1/resume-fit": fit() });
    renderApp(<ResumeReviewView jobId="j1" />);
    expect(await screen.findByRole("heading", { name: "Platform Engineer", level: 1 })).toBeInTheDocument();
    expect(screen.getByRole("meter", { name: "Resume fit" })).toHaveAttribute("aria-valuenow", "58");
    expect(screen.getByText("Partial fit")).toBeInTheDocument();
    expect(screen.getByText(/not a prediction/i)).toBeInTheDocument();

    const reqs = screen.getByRole("region", { name: /requirements checked/i });
    const k8s = within(reqs).getByText("kubernetes").closest("li")!;
    expect(k8s).toHaveTextContent("Missing");
    expect(k8s).toHaveTextContent("Kubernetes knowledge"); // quotes the posting
    expect(within(reqs).getByText("python").closest("li")).toHaveTextContent("Built REST APIs in Python"); // quotes the resume

    const changes = screen.getByRole("region", { name: /what to change/i });
    const items = within(changes).getAllByRole("listitem");
    expect(items[0]).toHaveTextContent(/do first/i); // high priority first
    expect(items[0]).toHaveTextContent("Posting: Kubernetes knowledge");
    expect(screen.getByRole("link", { name: /original posting/i })).toHaveAttribute("href", "https://remotive.com/x/1");
  });

  it("asks for a resume instead of inventing a review", async () => {
    mockFetch({ "GET /api/v1/jobs/j1": JOB, "GET /api/v1/jobs/j1/resume-fit": { status: 404, body: { error: { code: "not_found", message: "resume not found" } } } });
    renderApp(<ResumeReviewView jobId="j1" />);
    expect(await screen.findByText(/upload a resume to get a review/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /upload a resume/i })).toHaveAttribute("href", "/app/resume");
    expect(screen.queryByRole("meter")).not.toBeInTheDocument();
  });

  it("creates tailored suggestions from the reviewed resume and opens the draft", async () => {
    const { calls } = mockFetch({
      "GET /api/v1/jobs/j1": JOB, "GET /api/v1/jobs/j1/resume-fit": fit(),
      "POST /api/v1/resumes/r1/tailor": { status: 201, body: { id: "d9" } },
    });
    renderApp(<ResumeReviewView jobId="j1" />);
    await userEvent.click(await screen.findByRole("button", { name: /create tailored suggestions/i }));
    await screen.findByRole("button", { name: /create tailored suggestions/i });
    expect(JSON.parse(String(calls.find((c) => c.key.startsWith("POST"))!.init!.body))).toEqual({ job_id: "j1" });
    expect(routerMock.push).toHaveBeenCalledWith("/app/resume/drafts/d9");
  });
});
