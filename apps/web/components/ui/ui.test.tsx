import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/State";
import { ScoreBar } from "@/components/ui/ScoreBar";
import { SelectField, TextField } from "@/components/ui/Field";
import { Tag } from "@/components/ui/Tag";

describe("Button", () => {
  it("primary shows the arrow glyph when asked and fires onClick", async () => {
    const onClick = vi.fn();
    render(<Button arrow onClick={onClick}>Find jobs</Button>);
    const btn = screen.getByRole("button", { name: /find jobs/i });
    expect(btn).toHaveTextContent("→");
    await userEvent.click(btn);
    expect(onClick).toHaveBeenCalledOnce();
  });

  it("is disabled and busy while loading, and never fires", async () => {
    const onClick = vi.fn();
    render(<Button loading onClick={onClick}>Save</Button>);
    const btn = screen.getByRole("button", { name: /save/i });
    expect(btn).toBeDisabled();
    expect(btn).toHaveAttribute("aria-busy", "true");
    await userEvent.click(btn);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("renders a link when href is given", () => {
    render(<Button href="/login" variant="outline">Log in</Button>);
    expect(screen.getByRole("link", { name: /log in/i })).toHaveAttribute("href", "/login");
  });
});

describe("ScoreBar", () => {
  it("exposes an accessible meter and clamps values", () => {
    const { rerender } = render(<ScoreBar label="Skills" value={86} />);
    const meter = screen.getByRole("meter", { name: /skills/i });
    expect(meter).toHaveAttribute("aria-valuenow", "86");
    expect(screen.getByText("86")).toBeInTheDocument();
    rerender(<ScoreBar label="Skills" value={140} />);
    expect(screen.getByRole("meter")).toHaveAttribute("aria-valuenow", "100");
    rerender(<ScoreBar label="Skills" value={-4} />);
    expect(screen.getByRole("meter")).toHaveAttribute("aria-valuenow", "0");
  });
});

describe("states", () => {
  it("loading is announced politely", () => {
    render(<LoadingState label="Loading jobs" />);
    expect(screen.getByRole("status")).toHaveTextContent(/loading jobs/i);
  });

  it("empty state shows title, hint and optional action", () => {
    render(<EmptyState title="No saved jobs" hint="Save a job to see it here." action={<Button href="/app/jobs">Browse</Button>} />);
    expect(screen.getByText("No saved jobs")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /browse/i })).toBeInTheDocument();
  });

  it("error state is an alert with the API message and a working retry", async () => {
    const retry = vi.fn();
    render(<ErrorState error={new ApiError(503, "llm_not_configured", "The AI provider is not configured on this server")} onRetry={retry} />);
    expect(screen.getByRole("alert")).toHaveTextContent(/not configured/i);
    await userEvent.click(screen.getByRole("button", { name: /try again/i }));
    expect(retry).toHaveBeenCalledOnce();
  });

  it("error state falls back to a generic message for unknown errors", () => {
    render(<ErrorState error={new Error("kaboom internal")} />);
    expect(screen.getByRole("alert")).toHaveTextContent(/something went wrong/i);
    expect(screen.getByRole("alert")).not.toHaveTextContent(/kaboom/);
  });
});

describe("form fields", () => {
  it("associates label, shows error and marks invalid", () => {
    render(<TextField label="Email" error="Enter a valid email" name="email" />);
    const input = screen.getByLabelText("Email");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(input).toHaveAccessibleDescription("Enter a valid email");
  });

  it("select renders options", async () => {
    render(<SelectField label="Level" options={[["entry", "Entry"], ["mid", "Mid"]]} defaultValue="entry" />);
    expect(screen.getByLabelText("Level")).toHaveValue("entry");
    await userEvent.selectOptions(screen.getByLabelText("Level"), "mid");
    expect(screen.getByLabelText("Level")).toHaveValue("mid");
  });
});

describe("Tag", () => {
  it("renders pill text", () => {
    render(<Tag tone="mint">remote</Tag>);
    expect(screen.getByText("remote")).toBeInTheDocument();
  });
});
