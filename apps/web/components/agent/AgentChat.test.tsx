import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { AgentChat } from "@/components/agent/AgentChat";
import { mockFetch, renderApp } from "@/tests/helpers";

const T1 = { id: "t1", title: "Flutter jobs", created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-02T00:00:00Z" };
const turn = (over = {}) => ({ message_id: "m2", reply: "Here are two Flutter roles.", steps: 2, usage: { total_tokens: 40 }, tool_calls: [{ tool: "search_jobs", ok: true, error: null, latency_ms: 12, arguments: { query: "flutter" } }], ...over });

describe("AgentChat", () => {
  it("shows a welcome state and creates a thread on the first message", async () => {
    const { calls } = mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": turn(),
    });
    renderApp(<AgentChat />);
    expect(await screen.findByText(/ask me to find jobs/i)).toBeInTheDocument();
    await userEvent.type(screen.getByRole("textbox", { name: /message/i }), "find flutter jobs");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    expect(await screen.findByText("Here are two Flutter roles.")).toBeInTheDocument();
    expect(screen.getByText("find flutter jobs")).toBeInTheDocument();
    expect(calls.map((c) => c.key)).toEqual(expect.arrayContaining(["POST /api/v1/agent/threads", "POST /api/v1/agent/threads/t1/messages"]));
    const sent = calls.find((c) => c.key === "POST /api/v1/agent/threads/t1/messages")!;
    expect(JSON.parse(String(sent.init!.body))).toEqual({ content: "find flutter jobs" });
    expect(screen.getByRole("textbox", { name: /message/i })).toHaveValue("");
  });

  it("shows execution status while waiting and tool indicators afterwards", async () => {
    let release: (v: unknown) => void = () => {};
    const slow = new Promise((r) => { release = r; });
    mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": () => slow.then(() => turn()),
    } as never);
    // route handlers returning promises are awaited via the Response body helper below
    renderApp(<AgentChat />);
    await userEvent.type(await screen.findByRole("textbox", { name: /message/i }), "hi");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    expect(await screen.findByRole("status")).toHaveTextContent(/working/i);
    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    release(null);
    const chip = await screen.findByText(/search_jobs/);
    expect(chip.closest("li")).toHaveTextContent(/✓|ok/i);
  });

  it("marks failed tool calls honestly", async () => {
    mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": turn({ reply: "I could not save that job.", tool_calls: [{ tool: "save_job", ok: false, error: { code: "not_found", message: "No job with that id" }, latency_ms: 3, arguments: {} }] }),
    });
    renderApp(<AgentChat />);
    await userEvent.type(await screen.findByRole("textbox", { name: /message/i }), "save it");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    const item = (await screen.findByText(/save_job/)).closest("li")!;
    expect(item).toHaveTextContent(/failed/i);
    expect(item).toHaveTextContent(/not_found/);
  });

  it("explains provider problems and keeps the conversation", async () => {
    mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": { status: 503, body: { error: { code: "llm_not_configured", message: "The AI provider is not configured on this server" } } },
    });
    renderApp(<AgentChat />);
    await userEvent.type(await screen.findByRole("textbox", { name: /message/i }), "hello");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/not configured/i);
    expect(screen.getByText("hello", { selector: "p" })).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: /message/i })).toHaveValue("hello"); // restored for retry
    expect(screen.getByRole("button", { name: /send/i })).toBeEnabled();
  });

  it("lists past conversations and loads their messages", async () => {
    mockFetch({
      "GET /api/v1/agent/threads": { items: [T1] },
      "GET /api/v1/agent/threads/t1": { ...T1, messages: [
        { id: "a", role: "user", content: "find flutter jobs", tool_calls: [], created_at: "x" },
        { id: "b", role: "assistant", content: "Found 3.", tool_calls: [{ tool: "search_jobs", ok: true, error: null }], created_at: "y" },
      ] },
    });
    renderApp(<AgentChat />);
    await userEvent.click(await screen.findByRole("button", { name: /flutter jobs/i }));
    expect(await screen.findByText("Found 3.")).toBeInTheDocument();
    expect(screen.getByText("find flutter jobs")).toBeInTheDocument();
    expect(screen.getByText(/search_jobs/)).toBeInTheDocument();
  });

  it("starts a fresh conversation on demand", async () => {
    mockFetch({ "GET /api/v1/agent/threads": { items: [T1] }, "GET /api/v1/agent/threads/t1": { ...T1, messages: [{ id: "a", role: "user", content: "old msg", tool_calls: [], created_at: "x" }] } });
    renderApp(<AgentChat />);
    await userEvent.click(await screen.findByRole("button", { name: /flutter jobs/i }));
    await screen.findByText("old msg");
    await userEvent.click(screen.getByRole("button", { name: /new conversation/i }));
    expect(screen.queryByText("old msg")).not.toBeInTheDocument();
    expect(screen.getByText(/ask me to find jobs/i)).toBeInTheDocument();
  });

  it("shows an error when conversations cannot be loaded", async () => {
    mockFetch({ "GET /api/v1/agent/threads": { status: 503, body: { error: { code: "agent_unavailable", message: "The assistant is temporarily unavailable" } } } });
    renderApp(<AgentChat />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/temporarily unavailable/i);
  });

  it("does not send blank messages", async () => {
    const { calls } = mockFetch({ "GET /api/v1/agent/threads": { items: [] } });
    renderApp(<AgentChat />);
    await screen.findByText(/ask me to find jobs/i);
    expect(screen.getByRole("button", { name: /send/i })).toBeDisabled();
    expect(calls.filter((c) => c.key.startsWith("POST"))).toHaveLength(0);
    void waitFor; void within;
  });
});
