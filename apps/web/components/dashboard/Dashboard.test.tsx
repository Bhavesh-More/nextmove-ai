import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Dashboard } from "@/components/dashboard/Dashboard";
import { job, match, profile } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const rec = (title: string, missing: string[]) => ({ job: job({ title, id: title }), match: match({ missing_skills: missing, overall_score: 77 }), retrieval_score: 0.1 });
const routes = (extra = {}) => ({
  "GET /api/v1/profile": profile,
  "GET /api/v1/recommendations": { items: [rec("Backend Engineer", ["kubernetes", "go"]), rec("API Engineer", ["kubernetes"])], total: 2, page: 1, page_size: 5 },
  "GET /api/v1/saved-jobs": { items: [{}, {}, {}] },
  "GET /api/v1/agent/threads": { items: [{ id: "t1", title: "Flutter jobs", created_at: "x", updated_at: "2026-01-02T00:00:00Z" }] },
  ...extra,
});

describe("Dashboard", () => {
  it("summarises the candidate, recommendations, saved count, agent activity and skill gaps from real API data", async () => {
    mockFetch(routes());
    renderApp(<Dashboard />);
    expect(await screen.findByText("Aspiring backend engineer")).toBeInTheDocument();
    expect(screen.getByText("backend")).toBeInTheDocument(); // interest tag
    const recs = await screen.findByRole("region", { name: /recommended jobs/i });
    expect(within(recs).getByText("Backend Engineer")).toBeInTheDocument();
    expect(within(recs).getAllByText(/77/).length).toBeGreaterThan(0);
    expect(await screen.findByText("3")).toBeInTheDocument(); // saved count
    expect(screen.getByText("Flutter jobs")).toBeInTheDocument();
    const gaps = screen.getByRole("region", { name: /skill gaps/i });
    // kubernetes is missing in both recommendations, go in one: ranked by frequency
    expect(within(gaps).getAllByRole("listitem")[0]).toHaveTextContent(/kubernetes.*2/i);
  });

  it("degrades per section: one failing call does not blank the dashboard", async () => {
    mockFetch(routes({ "GET /api/v1/recommendations": { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } }));
    renderApp(<Dashboard />);
    expect(await screen.findByText("Aspiring backend engineer")).toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
    expect(screen.getByText("Flutter jobs")).toBeInTheDocument();
  });

  it("guides a new user with an empty profile", async () => {
    mockFetch(routes({
      "GET /api/v1/profile": { ...profile, headline: null, career_interests: [], skills: [] },
      "GET /api/v1/recommendations": { items: [], total: 0, page: 1, page_size: 5 },
      "GET /api/v1/saved-jobs": { items: [] },
      "GET /api/v1/agent/threads": { items: [] },
    }));
    renderApp(<Dashboard />);
    expect(await screen.findByText(/complete your profile/i)).toBeInTheDocument();
    expect(screen.getByText(/no agent activity yet/i)).toBeInTheDocument();
  });
});
