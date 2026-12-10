import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { routerMock } from "@/vitest.setup";
import { AppShell } from "@/components/app/AppShell";
import { renderApp } from "@/tests/helpers";

describe("AppShell", () => {
  it("renders navigation and children for a signed-in demo user", async () => {
    renderApp(<AppShell><p>page body</p></AppShell>);
    expect(screen.getByText("page body")).toBeInTheDocument();
    for (const name of ["Dashboard", "Agent", "Jobs", "Saved", "Profile", "Resume", "Evaluations"]) {
      expect(screen.getByRole("link", { name })).toBeInTheDocument();
    }
    expect(screen.getByRole("link", { name: "Dashboard" })).toHaveAttribute("aria-current", "page");
    await userEvent.click(screen.getByRole("button", { name: /account menu/i }));
    expect(screen.getByText(/demo identity/i)).toBeInTheDocument();
    expect(screen.getByText("tester@example.com")).toBeInTheDocument();
  });

  it("redirects to /login when there is no identity", async () => {
    renderApp(<AppShell><p>secret</p></AppShell>, null);
    await waitFor(() => expect(routerMock.replace).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("secret")).not.toBeInTheDocument();
  });

  it("closes the account menu with Escape or an outside press", async () => {
    renderApp(<AppShell><p>x</p></AppShell>);
    const trigger = screen.getByRole("button", { name: /account menu/i });
    await userEvent.click(trigger);
    expect(screen.getByRole("menu")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
    await userEvent.click(trigger);
    await userEvent.click(document.body);
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("signs out and returns to the login page", async () => {
    renderApp(<AppShell><p>x</p></AppShell>);
    await userEvent.click(screen.getByRole("button", { name: /account menu/i }));
    await userEvent.click(screen.getByRole("menuitem", { name: /sign out/i }));
    expect(window.localStorage.getItem("nextmove.demo_identity")).toBeNull();
    expect(routerMock.replace).toHaveBeenCalledWith("/login");
  });
});
