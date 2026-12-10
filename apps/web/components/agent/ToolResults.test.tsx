import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { extractResults, JobResultCard, ReviewResultCard } from "@/components/agent/ToolResults";

const brief = (id: string, over = {}) => ({ id, title: `Role ${id}`, company: "Acme", location: "Pune", work_mode: "remote", employment_type: "internship", is_demo: false, match_score: 71, ...over });

describe("agent tool results", () => {
  it("collects jobs from search, recommendations and saved lists without duplicates", () => {
    const { jobs } = extractResults([
      { tool: "search_jobs", ok: true, output: { total: 2, jobs: [brief("a"), brief("b")] } },
      { tool: "get_recommendations", ok: true, output: { items: [{ job: brief("a"), overall_score: 80, missing_skills: ["docker", "k8s", "go", "x"] }] } },
      { tool: "get_saved_jobs", ok: false, output: { items: [{ job: brief("z") }] } }, // failed calls are never shown as results
    ]);
    expect(jobs.map((j) => j.brief.id)).toEqual(["a", "b"]);
    expect(jobs[0]).toMatchObject({ score: 80, missing: ["docker", "k8s", "go"] }); // later richer data wins, capped to 3
  });

  it("hides a score for excluded jobs and caps cards at five", () => {
    const many = Array.from({ length: 8 }, (_, i) => brief(String(i), i === 0 ? { excluded: true } : {}));
    const { jobs } = extractResults([{ tool: "search_jobs", ok: true, output: { total: 8, jobs: many } }]);
    expect(jobs).toHaveLength(5);
    expect(jobs[0]!.score).toBeNull();
  });

  it("renders a job card linking to the job and its resume review", () => {
    render(<ul><JobResultCard r={{ brief: brief("a"), score: 71, missing: ["docker"] }} /></ul>);
    expect(screen.getByRole("link", { name: "Role a" })).toHaveAttribute("href", "/app/jobs/a");
    expect(screen.getByRole("link", { name: /review resume/i })).toHaveAttribute("href", "/app/jobs/a/review");
    expect(screen.getByText(/missing: docker/i)).toBeInTheDocument();
  });

  it("renders the agent's resume review with its fixes", () => {
    const { review } = extractResults([{ tool: "review_resume_for_job", ok: true, output: { job: brief("a"), fit_score: 64, outlook: "Good fit", missing_required: ["kubernetes"], weak_required: [], top_fixes: ["Add a bullet showing kubernetes."], note: "" } }]);
    render(<ReviewResultCard r={review!} />);
    expect(screen.getByRole("meter", { name: "Resume fit" })).toHaveAttribute("aria-valuenow", "64");
    expect(screen.getByText(/missing required/i).closest("p")).toHaveTextContent("kubernetes");
    expect(screen.getByRole("link", { name: /full review/i })).toHaveAttribute("href", "/app/jobs/a/review");
  });
});
