import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { routerMock } from "@/vitest.setup";
import { AuthForm } from "@/components/auth/AuthForm";
import { DemoAccess } from "@/components/auth/DemoAccess";
import { AuthProvider } from "@/lib/auth/provider";

describe("AuthForm (placeholder)", () => {
  it("login: shows the pending notice, links to signup and never sends credentials anywhere", async () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    render(<AuthForm mode="login" />);
    expect(screen.getByRole("note")).toHaveTextContent(/authentication.*not connected yet/i);
    expect(screen.getByRole("link", { name: /sign up/i })).toHaveAttribute("href", "/signup");
    await userEvent.type(screen.getByLabelText(/email/i), "me@example.com");
    await userEvent.type(screen.getByLabelText(/password/i), "hunter2-secret");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(screen.getByRole("status")).toHaveTextContent(/pending/i);
    expect(JSON.stringify(window.localStorage)).not.toContain("hunter2");
    expect(JSON.stringify(window.sessionStorage)).not.toContain("hunter2");
    vi.unstubAllGlobals();
  });

  it("signup: has name, email, password and links back to login", () => {
    render(<AuthForm mode="signup" />);
    expect(screen.getByLabelText(/name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^password/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /log in/i })).toHaveAttribute("href", "/login");
  });

  it("validates required fields before showing the pending message", async () => {
    render(<AuthForm mode="login" />);
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));
    expect(screen.getAllByText(/required|valid email/i).length).toBeGreaterThan(0);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});

describe("DemoAccess (development only)", () => {
  it("renders nothing when disabled", () => {
    const { container } = render(<AuthProvider><DemoAccess enabled={false} /></AuthProvider>);
    expect(container).toBeEmptyDOMElement();
  });

  it("is clearly labelled and signs in with a demo identity, then navigates to the app", async () => {
    render(<AuthProvider><DemoAccess enabled /></AuthProvider>);
    expect(screen.getByText(/development only/i)).toBeInTheDocument();
    expect(screen.getByText(/not real authentication/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /continue with demo access/i }));
    expect(window.localStorage.getItem("nextmove.demo_identity")).toBe("demo@nextmove.dev");
    expect(routerMock.push).toHaveBeenCalledWith("/app/dashboard");
  });

  it("rejects an invalid demo email", async () => {
    render(<AuthProvider><DemoAccess enabled /></AuthProvider>);
    const input = screen.getByLabelText(/demo email/i);
    await userEvent.clear(input);
    await userEvent.type(input, "nope");
    await userEvent.click(screen.getByRole("button", { name: /continue with demo access/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/valid email/i);
    expect(routerMock.push).not.toHaveBeenCalled();
  });
});
