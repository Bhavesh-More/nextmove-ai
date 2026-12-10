import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { EvaluationsDashboard } from "@/components/evaluations/EvaluationsDashboard";
import { mockFetch, renderApp } from "@/tests/helpers";

const metrics = (n: number) => ({ "precision@5": n, "ndcg@10": n, mrr: n });
const report = {
  config: { methods: ["keyword", "hybrid"], ks: [5, 10] },
  dataset: { version: "benchmark_v1", personas: 22, jobs: 110, judged_pairs: 2420, human_reviewed_pairs: 0, labelling: "rule-derived from generated role families; not human-reviewed" },
  retrieval: { keyword: metrics(0.5), hybrid: metrics(0.8) },
  latency_ms: { keyword: { p50: 3, p95: 5 }, hybrid: { p50: 12, p95: 20 } },
  explanation: { evidence_coverage: 1, unsupported_claim_rate: 0, structured_output_validity: 1, lines_checked: 900 },
  fairness: { passed: true, variants_tested: 8, max_score_delta: 0, rank_changes: 0, disclaimer: "Automated regression check on controlled synthetic profiles. It is not a bias audit." },
  memory: { accuracy: 1, scenarios: 8, failures: [] },
  tool_layer: { success_rate: 1, calls: 8 },
  agent: { status: "skipped", reason: "agent evaluation not requested" },
  system: { error_rate: 0, llm_total_tokens: 0, estimated_llm_cost_usd: null },
};
const brief = (id: string, status = "completed", hybrid = 0.8) => ({ id, status, created_at: "2026-01-02T00:00:00Z", finished_at: "2026-01-02T00:01:00Z", dataset_version: "benchmark_v1", summary: { keyword: metrics(0.5), hybrid: metrics(hybrid) } });
const detail = (id: string, over = {}) => ({ ...brief(id), config: report.config, report, error: null, results: [], ...over });

describe("EvaluationsDashboard", () => {
  it("renders real run data: method comparison, dataset honesty, and every metric group", async () => {
    mockFetch({ "GET /api/v1/evaluations": { items: [brief("e1")] }, "GET /api/v1/evaluations/e1": detail("e1") });
    renderApp(<EvaluationsDashboard />);
    const table = await screen.findByRole("table", { name: /ranking methods/i });
    const hybrid = within(table).getByRole("row", { name: /hybrid/i });
    expect(within(hybrid).getAllByText("0.800").length).toBeGreaterThan(0);
    expect(within(table).getByRole("row", { name: /keyword/i })).toHaveTextContent("0.500");
    expect(screen.getByText(/not human-reviewed/i)).toBeInTheDocument();
    expect(screen.getByText(/2,?420/)).toBeInTheDocument();
    expect(screen.getByText(/not a bias audit/i)).toBeInTheDocument();
    expect(screen.getByText(/agent evaluation not requested/i)).toBeInTheDocument(); // unrun metrics are labelled, never faked
    expect(screen.getByText(/evidence coverage/i)).toBeInTheDocument();
    expect(screen.getByText(/memory accuracy/i)).toBeInTheDocument();
  });

  it("compares runs over time using stored summaries", async () => {
    mockFetch({
      "GET /api/v1/evaluations": { items: [brief("e2", "completed", 0.9), brief("e1", "completed", 0.8)] },
      "GET /api/v1/evaluations/e2": detail("e2"),
    });
    renderApp(<EvaluationsDashboard />);
    const runs = await screen.findByRole("table", { name: /evaluation runs/i });
    expect(within(runs).getAllByRole("row")).toHaveLength(3); // header + 2
    expect(within(runs).getByText("0.900")).toBeInTheDocument();
    expect(within(runs).getByText("0.800")).toBeInTheDocument();
  });

  it("starts a run and shows it as queued", async () => {
    let started = false;
    const { calls } = mockFetch({
      "GET /api/v1/evaluations": () => ({ items: started ? [brief("e9", "queued")] : [] }),
      "POST /api/v1/evaluations/run": () => { started = true; return { status: 202, body: brief("e9", "queued") }; },
      "GET /api/v1/evaluations/e9": detail("e9", { status: "queued", report: null }),
    });
    renderApp(<EvaluationsDashboard />);
    await userEvent.click(await screen.findByRole("button", { name: /run evaluation/i }));
    await waitFor(() => expect(calls.some((c) => c.key === "POST /api/v1/evaluations/run")).toBe(true));
    expect(await screen.findByText(/queued/i)).toBeInTheDocument();
  });

  it("shows the empty state before any run", async () => {
    mockFetch({ "GET /api/v1/evaluations": { items: [] } });
    renderApp(<EvaluationsDashboard />);
    expect(await screen.findByText(/no evaluation runs yet/i)).toBeInTheDocument();
  });

  it("shows failed runs with their error and no metrics", async () => {
    mockFetch({ "GET /api/v1/evaluations": { items: [brief("e1", "failed")] }, "GET /api/v1/evaluations/e1": detail("e1", { status: "failed", report: null, error: "Evaluation failed (RuntimeError)" }) });
    renderApp(<EvaluationsDashboard />);
    expect(await screen.findByText(/evaluation failed \(runtimeerror\)/i)).toBeInTheDocument();
    expect(screen.queryByRole("table", { name: /ranking methods/i })).not.toBeInTheDocument();
  });

  it("shows an error state when the list cannot be loaded", async () => {
    mockFetch({ "GET /api/v1/evaluations": { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } });
    renderApp(<EvaluationsDashboard />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
  });
});
