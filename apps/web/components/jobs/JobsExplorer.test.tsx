import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { JobsExplorer } from "@/components/jobs/JobsExplorer";
import { job, page } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const A = job({ id: "aaaaaaaa-0000-0000-0000-000000000001", title: "Backend Engineer", match_score: 82 });
const B = job({ id: "aaaaaaaa-0000-0000-0000-000000000002", title: "Data Analyst", company: "Lumen Demo Works", match_score: 41, required_skills: ["sql"] });

function routes(extra = {}) {
  return {
    "GET /api/v1/jobs": page([A, B], 25),
    "GET /api/v1/saved-jobs": { items: [] },
    ...extra,
  };
}

describe("JobsExplorer", () => {
  it("shows loading, then job cards with match scores and demo labelling", async () => {
    mockFetch(routes());
    renderApp(<JobsExplorer />);
    expect(screen.getByRole("status")).toBeInTheDocument();
    const card = (await screen.findByRole("article", { name: /backend engineer/i }));
    expect(within(card).getByText("Northwind Demo Labs")).toBeInTheDocument();
    expect(within(card).getByText("Pune, India")).toBeInTheDocument();
    expect(within(card).getByRole("meter", { name: /match/i })).toHaveAttribute("aria-valuenow", "82");
    expect(screen.getByText(/fictional demonstration listings/i)).toBeInTheDocument(); // disclosed once, not on every card
    expect(within(card).getByText("python")).toBeInTheDocument();
    expect(within(card).getByText("At Northwind you will build the APIs behind the product.")).toBeInTheDocument();
    expect(screen.getByText(/25 jobs/i)).toBeInTheDocument();
  });

  it("searches with the typed query", async () => {
    const { calls } = mockFetch(routes());
    renderApp(<JobsExplorer />);
    await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.type(screen.getByRole("searchbox", { name: /search jobs/i }), "react frontend");
    await userEvent.click(screen.getByRole("button", { name: /^search$/i }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.get("q")).toBe("react frontend"));
    expect(calls.at(-1)!.url.searchParams.get("page")).toBe("1");
  });

  it("applies filters and resets to page 1", async () => {
    const { calls } = mockFetch(routes());
    renderApp(<JobsExplorer />);
    await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.click(screen.getByRole("button", { name: "Internship" }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.getAll("employment_type")).toEqual(["internship"]));
    expect(screen.getByRole("button", { name: "Internship" })).toHaveAttribute("aria-pressed", "true");
    await userEvent.click(screen.getByRole("button", { name: /remote only/i }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.getAll("work_mode")).toEqual(["remote"]));
    await userEvent.click(screen.getByRole("button", { name: "Newest" }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.get("sort")).toBe("newest"));
  });

  it("clears all filters at once", async () => {
    const { calls } = mockFetch(routes());
    renderApp(<JobsExplorer />);
    await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.click(screen.getByRole("button", { name: "Contract" }));
    await userEvent.click(screen.getByRole("button", { name: /remote only/i }));
    await userEvent.click(await screen.findByRole("button", { name: /clear filters/i }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.has("employment_type")).toBe(false));
    expect(calls.at(-1)!.url.searchParams.has("work_mode")).toBe(false);
    expect(screen.queryByRole("button", { name: /clear filters/i })).not.toBeInTheDocument();
  });

  it("paginates", async () => {
    const { calls } = mockFetch(routes());
    renderApp(<JobsExplorer />);
    await screen.findByRole("article", { name: /backend engineer/i });
    expect(screen.getByRole("button", { name: /previous/i })).toBeDisabled();
    expect(screen.getByText(/page 1 of 3/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /next/i }));
    await waitFor(() => expect(calls.at(-1)!.url.searchParams.get("page")).toBe("2"));
    expect(await screen.findByText(/page 2 of 3/i)).toBeInTheDocument();
  });

  it("shows an empty state when nothing matches", async () => {
    mockFetch(routes({ "GET /api/v1/jobs": page([], 0) }));
    renderApp(<JobsExplorer />);
    expect(await screen.findByText(/no jobs match/i)).toBeInTheDocument();
  });

  it("shows an error with retry", async () => {
    let fail = true;
    mockFetch(routes({
      "GET /api/v1/jobs": () => (fail ? { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } : page([A])),
    }));
    renderApp(<JobsExplorer />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
    fail = false;
    await userEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(await screen.findByRole("article", { name: /backend engineer/i })).toBeInTheDocument();
  });

  it("saves and unsaves a job", async () => {
    const { calls } = mockFetch(routes({
      [`POST /api/v1/jobs/${A.id}/save`]: { job_id: A.id, status: "saved", saved_at: "2026-01-01T00:00:00Z" },
      [`DELETE /api/v1/saved-jobs/${A.id}`]: () => ({ status: 200, body: null }),
    }));
    renderApp(<JobsExplorer />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.click(within(card).getByRole("button", { name: /save job/i }));
    expect(await within(card).findByRole("button", { name: /saved/i })).toHaveAttribute("aria-pressed", "true");
    expect(calls.some((c) => c.key === `POST /api/v1/jobs/${A.id}/save`)).toBe(true);
    await userEvent.click(within(card).getByRole("button", { name: /saved/i }));
    await waitFor(() => expect(within(card).getByRole("button", { name: /save job/i })).toBeInTheDocument());
    expect(calls.some((c) => c.key === `DELETE /api/v1/saved-jobs/${A.id}`)).toBe(true);
  });

  it("marks jobs the user's dealbreakers exclude instead of presenting a score", async () => {
    mockFetch(routes({ "GET /api/v1/jobs": page([job({ excluded: true, match_score: 0 })]) }));
    renderApp(<JobsExplorer />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    expect(within(card).getByText(/excluded by your preferences/i)).toBeInTheDocument();
    expect(within(card).queryByRole("meter")).not.toBeInTheDocument();
  });

  it("reflects already-saved jobs", async () => {
    mockFetch(routes({ "GET /api/v1/saved-jobs": { items: [{ job_id: A.id, status: "saved", saved_at: "x", job: A, match: {} }] } }));
    renderApp(<JobsExplorer />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    expect(await within(card).findByRole("button", { name: /saved/i })).toHaveAttribute("aria-pressed", "true");
  });

  it("surfaces a failed save without losing the card", async () => {
    mockFetch(routes({ [`POST /api/v1/jobs/${A.id}/save`]: { status: 404, body: { error: { code: "not_found", message: "Job not found" } } } }));
    renderApp(<JobsExplorer />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.click(within(card).getByRole("button", { name: /save job/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/job not found/i);
    expect(within(card).getByRole("button", { name: /save job/i })).toBeInTheDocument();
  });
});
