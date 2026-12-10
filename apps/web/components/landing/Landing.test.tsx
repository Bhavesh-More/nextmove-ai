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

  it("explains the three real steps and labels the illustration as an example", () => {
    render(<Home />);
    expect(screen.getAllByRole("listitem").some((li) => /upload your resume/i.test(li.textContent ?? ""))).toBe(true);
    expect(screen.getByText(/get jobs with reasons/i)).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /example match card/i })).toBeInTheDocument();
    expect(screen.getByText(/example · not real data/i)).toBeInTheDocument(); // illustration never passes as real data
    expect(screen.getAllByText(/demonstration data/i).length).toBeGreaterThan(0);
  });
});
