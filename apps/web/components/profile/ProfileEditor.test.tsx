import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ProfileEditor } from "@/components/profile/ProfileEditor";
import { prefs, profile } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const routes = (extra = {}) => ({ "GET /api/v1/profile": profile, "GET /api/v1/preferences": prefs, ...extra });

describe("ProfileEditor", () => {
  it("loads the profile into the form", async () => {
    mockFetch(routes());
    renderApp(<ProfileEditor />);
    expect(await screen.findByLabelText(/headline/i)).toHaveValue("Aspiring backend engineer");
    expect(screen.getByLabelText(/^location$/i)).toHaveValue("Pune");
    expect(screen.getByLabelText(/experience level/i)).toHaveValue("junior");
    expect(screen.getByLabelText(/career interests/i)).toHaveValue("backend, ml");
    expect(screen.getByLabelText(/^skills/i)).toHaveValue("Python, SQL");
    expect(screen.getByText(/acme labs/i)).toBeInTheDocument();
  });

  it("saves edits as arrays and keeps experience/education intact", async () => {
    const { calls } = mockFetch(routes({ "PUT /api/v1/profile": profile }));
    renderApp(<ProfileEditor />);
    const interests = await screen.findByLabelText(/career interests/i);
    await userEvent.clear(interests);
    await userEvent.type(interests, "data, ml , ");
    const skills = screen.getByLabelText(/^skills/i);
    await userEvent.clear(skills);
    await userEvent.type(skills, "Python, Go");
    await userEvent.click(screen.getByRole("button", { name: /save profile/i }));
    expect(await screen.findByText(/profile saved/i)).toBeInTheDocument();
    const body = JSON.parse(String(calls.find((c) => c.key === "PUT /api/v1/profile")!.init!.body));
    expect(body.career_interests).toEqual(["data", "ml"]);
    expect(body.skills).toEqual([{ name: "Python" }, { name: "Go" }]);
    expect(body.experience[0].company).toBe("Acme Labs");
    expect(body.education[0].institution).toBe("Pune University");
    expect(body.experience_level).toBe("junior");
  });

  it("shows server validation errors", async () => {
    mockFetch(routes({ "PUT /api/v1/profile": { status: 422, body: { error: { code: "validation_error", message: "Request validation failed" } } } }));
    renderApp(<ProfileEditor />);
    await userEvent.click(await screen.findByRole("button", { name: /save profile/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/validation failed/i);
  });

  it("shows stored preferences with whether they were stated or inferred", async () => {
    mockFetch(routes());
    renderApp(<ProfileEditor />);
    expect(await screen.findByLabelText(/remote/i)).toBeChecked();
    expect(screen.getByLabelText(/minimum salary/i)).toHaveValue(900000);
    expect(screen.getByText(/inferred by the agent/i)).toBeInTheDocument();
  });

  it("saves preferences and reports ones that were not applied", async () => {
    const { calls } = mockFetch(routes({ "PUT /api/v1/preferences": { results: [{ key: "work_modes", applied: true }, { key: "salary_min", applied: false, reason: "Invalid value for salary_min" }] } }));
    renderApp(<ProfileEditor />);
    await userEvent.click(await screen.findByLabelText(/hybrid/i));
    await userEvent.type(screen.getByLabelText(/excluded companies/i), "Acme, Globex");
    await userEvent.click(screen.getByRole("button", { name: /save preferences/i }));
    expect(await screen.findByText(/invalid value for salary_min/i)).toBeInTheDocument();
    const body = JSON.parse(String(calls.find((c) => c.key === "PUT /api/v1/preferences")!.init!.body));
    const byKey = Object.fromEntries(body.preferences.map((p: { key: string; value: unknown }) => [p.key, p.value]));
    expect(byKey.work_modes).toEqual(["remote", "hybrid"]);
    expect(byKey.excluded_companies).toEqual(["Acme", "Globex"]);
    expect(byKey.salary_min).toBe(900000);
  });

  it("shows an error state with retry when loading fails", async () => {
    let fail = true;
    mockFetch(routes({ "GET /api/v1/profile": () => (fail ? { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } : profile) }));
    renderApp(<ProfileEditor />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
    fail = false;
    await userEvent.click(screen.getByRole("button", { name: /try again/i }));
    await waitFor(() => expect(screen.getByLabelText(/headline/i)).toBeInTheDocument());
  });
});
