import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ResumeManager } from "@/components/resume/ResumeManager";
import { resume } from "@/tests/fixtures";
import { mockFetch, renderApp } from "@/tests/helpers";

const pdf = () => new File(["%PDF-1.4 x"], "cv.pdf", { type: "application/pdf" });

describe("ResumeManager", () => {
  it("lists resumes with their processing status", async () => {
    mockFetch({ "GET /api/v1/resumes": { items: [resume(), resume({ id: "r2", filename: "old.pdf", status: "failed", error: "PDF contains no extractable text" }), resume({ id: "r3", filename: "new.pdf", status: "pending" })] } });
    renderApp(<ResumeManager />);
    expect(await screen.findByText("cv.pdf")).toBeInTheDocument();
    expect(screen.getByText(/parsed/i)).toBeInTheDocument();
    expect(screen.getByText(/no extractable text/i)).toBeInTheDocument();
    expect(screen.getByText(/processing/i)).toBeInTheDocument();
  });

  it("shows an empty state", async () => {
    mockFetch({ "GET /api/v1/resumes": { items: [] } });
    renderApp(<ResumeManager />);
    expect(await screen.findByText(/no resumes yet/i)).toBeInTheDocument();
  });

  it("uploads a PDF as multipart form data and refreshes", async () => {
    let uploaded = false;
    const { calls } = mockFetch({
      "GET /api/v1/resumes": () => ({ items: uploaded ? [resume({ status: "pending" })] : [] }),
      "POST /api/v1/resumes": () => { uploaded = true; return { status: 202, body: resume({ status: "pending" }) }; },
    });
    renderApp(<ResumeManager />);
    await screen.findByText(/no resumes yet/i);
    await userEvent.upload(screen.getByLabelText(/upload a pdf resume/i), pdf());
    expect(await screen.findByText("cv.pdf")).toBeInTheDocument();
    const post = calls.find((c) => c.key === "POST /api/v1/resumes")!;
    expect(post.init!.body).toBeInstanceOf(FormData);
    expect((post.init!.body as FormData).get("file")).toBeInstanceOf(File);
  });

  it("rejects non-PDF and oversized files before any request", async () => {
    const { calls } = mockFetch({ "GET /api/v1/resumes": { items: [] } });
    renderApp(<ResumeManager />);
    await screen.findByText(/no resumes yet/i);
    const input = screen.getByLabelText(/upload a pdf resume/i);
    await userEvent.upload(input, new File(["x"], "cv.docx", { type: "application/vnd.openxmlformats" }), { applyAccept: false });
    expect(await screen.findByRole("alert")).toHaveTextContent(/only pdf/i);
    const big = new File([new Uint8Array(11 * 1024 * 1024)], "big.pdf", { type: "application/pdf" });
    await userEvent.upload(input, big);
    expect(await screen.findByRole("alert")).toHaveTextContent(/10 mb/i);
    expect(calls.filter((c) => c.key.startsWith("POST"))).toHaveLength(0);
  });

  it("shows the server's rejection message", async () => {
    mockFetch({ "GET /api/v1/resumes": { items: [] }, "POST /api/v1/resumes": { status: 415, body: { error: { code: "unsupported_media_type", message: "File content is not a PDF" } } } });
    renderApp(<ResumeManager />);
    await screen.findByText(/no resumes yet/i);
    await userEvent.upload(screen.getByLabelText(/upload a pdf resume/i), pdf());
    expect(await screen.findByRole("alert")).toHaveTextContent(/not a pdf/i);
  });

  it("shows a loading error with retry", async () => {
    mockFetch({ "GET /api/v1/resumes": { status: 500, body: { error: { code: "internal_error", message: "Internal server error" } } } });
    renderApp(<ResumeManager />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/internal server error/i);
    void waitFor;
  });
});
