import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { routerMock } from "@/vitest.setup";
import { AppShell } from "@/components/app/AppShell";
import { renderApp } from "@/tests/helpers";

describe("AppShell", () => {
  it("renders navigation and children for a signed-in demo user", () => {
    renderApp(<AppShell><p>page body</p></AppShell>);
    expect(screen.getByText("page body")).toBeInTheDocument();
    for (const name of ["Dashboard", "Agent", "Jobs", "Saved", "Profile", "Resume", "Evaluations"]) {
      expect(screen.getByRole("link", { name })).toBeInTheDocument();
    }
    expect(screen.getByRole("link", { name: "Dashboard" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByText(/demo identity/i)).toBeInTheDocument();
  });

  it("redirects to /login when there is no identity", async () => {
    renderApp(<AppShell><p>secret</p></AppShell>, null);
    await waitFor(() => expect(routerMock.replace).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("secret")).not.toBeInTheDocument();
  });

  it("signs out and returns to the landing page", async () => {
    renderApp(<AppShell><p>x</p></AppShell>);
    await userEvent.click(screen.getByRole("button", { name: /sign out/i }));
    expect(window.localStorage.getItem("nextmove.demo_identity")).toBeNull();
    expect(routerMock.replace).toHaveBeenCalledWith("/login");
  });
});
