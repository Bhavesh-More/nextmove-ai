import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SavedJobsView } from "@/components/saved/SavedJobsView";
import { job, match } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const item = (over = {}) => ({ job_id: job().id, status: "saved", saved_at: "2026-01-01T00:00:00Z", job: job(), match: match(), ...over });

describe("SavedJobsView", () => {
  it("lists saved jobs with status and match score", async () => {
    mockFetch({ "GET /api/v1/saved-jobs": { items: [item()] } });
    renderApp(<SavedJobsView />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    expect(within(card).getByLabelText(/status/i)).toHaveValue("saved");
    expect(within(card).getByRole("meter", { name: /match/i })).toHaveAttribute("aria-valuenow", "82");
  });

  it("updates the status", async () => {
    const { calls } = mockFetch({ "GET /api/v1/saved-jobs": { items: [item()] }, [`PATCH /api/v1/saved-jobs/${job().id}`]: { job_id: job().id, status: "applied", saved_at: "x" } });
    renderApp(<SavedJobsView />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.selectOptions(within(card).getByLabelText(/status/i), "applied");
    await waitFor(() => expect(calls.some((c) => c.key.startsWith("PATCH"))).toBe(true));
    expect(JSON.parse(String(calls.find((c) => c.key.startsWith("PATCH"))!.init!.body))).toEqual({ status: "applied" });
  });

  it("removes a saved job", async () => {
    mockFetch({ "GET /api/v1/saved-jobs": { items: [item()] }, [`DELETE /api/v1/saved-jobs/${job().id}`]: { status: 204, body: null } });
    renderApp(<SavedJobsView />);
    const card = await screen.findByRole("article", { name: /backend engineer/i });
    await userEvent.click(within(card).getByRole("button", { name: /remove/i }));
    await waitFor(() => expect(screen.queryByRole("article", { name: /backend engineer/i })).not.toBeInTheDocument());
    expect(screen.getByText(/no saved jobs/i)).toBeInTheDocument();
  });

  it("shows empty and error states", async () => {
    mockFetch({ "GET /api/v1/saved-jobs": { items: [] } });
    const { unmount } = renderApp(<SavedJobsView />);
    expect(await screen.findByText(/no saved jobs/i)).toBeInTheDocument();
    unmount();
    mockFetch({ "GET /api/v1/saved-jobs": { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } });
    renderApp(<SavedJobsView />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
  });
});
