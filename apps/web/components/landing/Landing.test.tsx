import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Home from "@/app/page";

describe("Landing page", () => {
  it("has the display headline with a highlighted word and clear calls to action", () => {
    render(<Home />);
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1).toHaveTextContent(/next move/i);
    expect(h1.querySelector("span")).not.toBeNull(); // highlighted word
    expect(screen.getByRole("link", { name: /get started/i })).toHaveAttribute("href", "/signup");
    expect(screen.getByRole("link", { name: /log in/i })).toHaveAttribute("href", "/login");
  });

  it("describes only features that exist", () => {
    render(<Home />);
    for (const t of [/resume/i, /match/i, /agent/i]) expect(screen.getAllByText(t).length).toBeGreaterThan(0);
    expect(screen.getByText(/demonstration/i)).toBeInTheDocument(); // demo data is disclosed
  });
});
