import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { FormattedDescription, parseDescription } from "@/components/jobs/FormattedDescription";

const RAW = "[DEMONSTRATION LISTING - fictional]\nAbout the role\nWe build APIs.\n\nResponsibilities\n- Design endpoints\n- Review code\nRequirements\n- Python\n<img src=x onerror=alert(1)>";

describe("FormattedDescription", () => {
  it("splits banner, headings, paragraphs and bullet lists", () => {
    const { banner, blocks } = parseDescription(RAW);
    expect(banner).toMatch(/fictional/);
    expect(blocks.map((b) => b.kind)).toEqual(["h", "p", "h", "ul", "h", "ul", "p"]);
    expect(blocks[3]).toEqual({ kind: "ul", items: ["Design endpoints", "Review code"] });
  });

  it("renders lists and headings as real elements but never interprets markup", () => {
    const { container } = render(<FormattedDescription text={RAW} />);
    expect(screen.getAllByRole("listitem")).toHaveLength(3);
    expect(screen.getByRole("heading", { name: "Responsibilities" })).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x onerror=alert(1)>")).toBeInTheDocument();
  });
});
