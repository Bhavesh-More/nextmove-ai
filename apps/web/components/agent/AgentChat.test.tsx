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

describe("AgentChat rich replies", () => {
  const job = { id: "j7", title: "Flutter Developer", company: "Acme", location: "Remote", work_mode: "remote", employment_type: "full_time", is_demo: false, match_score: 77 };

  it("shows found jobs as cards with follow-up actions, and renders markdown instead of raw syntax", async () => {
    mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": turn({ reply: "**Best fit** is below.\n\n- first\n- second", tool_calls: [{ tool: "search_jobs", ok: true, output: { total: 1, jobs: [job] } }] }),
    });
    renderApp(<AgentChat />);
    await userEvent.type(await screen.findByRole("textbox", { name: /message/i }), "flutter");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    const list = await screen.findByRole("list", { name: /jobs found/i });
    expect(within(list).getByRole("link", { name: "Flutter Developer" })).toHaveAttribute("href", "/app/jobs/j7");
    expect(within(list).getByRole("meter")).toHaveAttribute("aria-valuenow", "77");
    expect(screen.getByText("Best fit").tagName).toBe("STRONG");
    expect(screen.getByText("first").tagName).toBe("LI");
    expect(screen.getByRole("link", { name: /review my resume for the top job/i })).toHaveAttribute("href", "/app/jobs/j7/review");
  });

  it("never renders HTML from the reply", async () => {
    mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": turn({ reply: "hi <img src=x onerror=alert(1)> <script>alert(1)</script>", tool_calls: [] }),
    });
    const { container } = renderApp(<AgentChat />);
    await userEvent.type(await screen.findByRole("textbox", { name: /message/i }), "x");
    await userEvent.click(screen.getByRole("button", { name: /send/i }));
    await screen.findByText(/^hi/);
    expect(container.querySelector("img, script")).toBeNull();
  });

  it("starter cards send a ready-made prompt", async () => {
    const { calls } = mockFetch({
      "GET /api/v1/agent/threads": { items: [] },
      "POST /api/v1/agent/threads": T1,
      "POST /api/v1/agent/threads/t1/messages": turn(),
    });
    renderApp(<AgentChat />);
    await userEvent.click(await screen.findByRole("button", { name: /review my resume/i }));
    await screen.findByText("Here are two Flutter roles.");
    const sent = calls.find((c) => c.key === "POST /api/v1/agent/threads/t1/messages")!;
    expect(JSON.parse(String(sent.init!.body)).content).toMatch(/review my resume/i);
  });

  it("groups history by day with the newest conversations first", async () => {
    const now = new Date().toISOString();
    const old = new Date(Date.now() - 30 * 86_400_000).toISOString();
    mockFetch({ "GET /api/v1/agent/threads": { items: [{ ...T1, id: "o", title: "Old chat", updated_at: old }, { ...T1, id: "n", title: "New chat", updated_at: now }] } });
    renderApp(<AgentChat />);
    const nav = (await screen.findAllByRole("navigation", { name: /conversation history/i }))[0]!;
    const headings = within(nav).getAllByRole("heading").map((h) => h.textContent);
    expect(headings).toEqual(["Today", "Older"]);
  });
});
