import { expect, test } from "@playwright/test";
import path from "node:path";
import { appAlert, demoLogin, uniqueEmail } from "./helpers";

test.describe.configure({ mode: "serial" });

test("landing, placeholder auth and demo access", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("next move");
  await page.getByRole("link", { name: /get started/i }).click();
  await expect(page).toHaveURL(/\/signup/);
  await expect(page.getByRole("note")).toContainText(/not connected yet/i);
  await page.getByLabel("Name", { exact: true }).fill("Test User");
  await page.getByLabel("Email", { exact: true }).fill("t@example.com");
  await page.getByLabel("Password", { exact: true }).fill("password123");
  await page.getByRole("button", { name: /create account/i }).click();
  await expect(page.getByRole("status")).toContainText(/pending/i);
  await page.getByRole("link", { name: /log in/i }).click();
  await expect(page).toHaveURL(/\/login/);
  await demoLogin(page);
  await page.getByRole("button", { name: /account menu/i }).click();
  await expect(page.getByText(/demo identity/i)).toBeVisible();
});

test("protected pages redirect to login without an identity", async ({ page }) => {
  await page.goto("/app/jobs");
  await expect(page).toHaveURL(/\/login/);
});

test("search, open a job, see evidence-backed match, save it, find it in Saved", async ({ page }) => {
  const email = uniqueEmail();
  await demoLogin(page, email);

  // give the matcher something to work with
  await page.goto("/app/profile");
  await page.getByLabel("Headline").fill("Aspiring Flutter developer");
  await page.getByLabel("Career interests").fill("mobile app developer");
  await page.getByLabel(/^Skills/).fill("Flutter, Dart, REST");
  await page.getByLabel("Experience level").selectOption("junior");
  await page.getByRole("button", { name: /save profile/i }).click();
  await expect(page.getByText("Profile saved")).toBeVisible();

  await page.goto("/app/jobs");
  // fixtures are the only data the assertions below are known for; real postings come and go with the live sync
  await page.getByRole("group", { name: "Source" }).getByRole("button", { name: "Demo" }).click();
  await page.getByRole("searchbox", { name: /search jobs/i }).fill("flutter mobile app developer");
  const found = page.waitForResponse((r) => r.url().includes("/api/v1/jobs") && r.url().includes("q=flutter"));
  await page.getByRole("button", { name: /^search$/i }).click();
  await found;
  const first = page.getByRole("article").first();
  await expect(first).toBeVisible();
  await expect(page.getByText(/fictional demonstration listings/i)).toBeVisible();
  await expect(first.getByRole("meter", { name: /match score/i })).toBeVisible();

  const title = (await first.getByRole("heading").innerText()).trim();
  await first.getByRole("link", { name: title }).click();
  await expect(page.getByRole("heading", { level: 1, name: title })).toBeVisible();
  const why = page.getByRole("region", { name: /why this match/i });
  await expect(why).toBeVisible();
  await expect(why.getByText("Confirmed").first()).toBeVisible();
  await why.getByText("Show evidence").first().click();
  await expect(why.getByText(/↳/).first()).toBeVisible(); // evidence lines rendered

  await page.getByRole("button", { name: /save job/i }).click();
  await expect(page.getByRole("button", { name: /^saved$/i })).toBeVisible();

  await page.getByRole("link", { name: "Saved", exact: true }).click();
  await expect(page.getByRole("article", { name: title })).toBeVisible();
  const saved = page.waitForResponse((r) => r.request().method() === "PATCH" && r.url().includes("/saved-jobs/"));
  await page.getByRole("article", { name: title }).getByLabel("Status").selectOption("applied");
  expect((await saved).ok()).toBe(true); // reload only after the change reached the server
  await page.reload();
  await expect(page.getByRole("article", { name: title }).getByLabel("Status")).toHaveValue("applied");
});

test("profile and preferences persist across reloads; dealbreaker company is excluded from jobs", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/profile");
  await page.getByLabel("Excluded companies").fill("Northwind Demo Labs");
  await page.locator("label", { hasText: "Remote" }).click();
  await page.getByRole("button", { name: /save preferences/i }).click();
  await expect(page.getByText("Preferences saved")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Excluded companies")).toHaveValue("Northwind Demo Labs");
  await expect(page.getByLabel("Remote")).toBeChecked();

  await page.goto("/app/jobs");
  const flagged = page.getByRole("article").filter({ hasText: "Northwind Demo Labs" }).first();
  if (await flagged.count()) await expect(flagged.getByText(/excluded by your preferences/i)).toBeVisible();
});

test("resume upload is validated and processed by the background worker", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/resume");
  await expect(page.getByText(/no resumes yet/i)).toBeVisible();
  await page.getByLabel(/upload a pdf resume/i).setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("hello") });
  await expect(appAlert(page)).toContainText(/only pdf/i);
  await page.getByLabel(/upload a pdf resume/i).setInputFiles(path.join(__dirname, "fixtures", "resume.pdf"));
  await expect(page.getByText("resume.pdf")).toBeVisible();
  await expect(page.getByText("Parsed")).toBeVisible({ timeout: 60_000 });

  // parsed data feeds the profile
  await page.goto("/app/profile");
  await expect(page.getByLabel(/^Skills/)).toHaveValue(/Python/);
  await expect(page.getByText(/backend intern/i)).toBeVisible();
});

test("tailoring flow: draft is created, coverage is shown, nothing is auto-applied", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/resume");
  await page.getByLabel(/upload a pdf resume/i).setInputFiles(path.join(__dirname, "fixtures", "resume.pdf"));
  await expect(page.getByText("Parsed")).toBeVisible({ timeout: 60_000 });

  await page.goto("/app/jobs");
  await page.getByRole("searchbox", { name: /search jobs/i }).fill("backend engineer python fastapi");
  const results = page.waitForResponse((r) => r.url().includes("/api/v1/jobs") && r.url().includes("q=backend"));
  await page.getByRole("button", { name: /^search$/i }).click();
  await results; // read the title only from the searched list, not the one it replaces
  const first = page.getByRole("article").first();
  const title = (await first.getByRole("heading").innerText()).trim();
  await first.getByRole("link", { name: title }).click();
  await page.getByRole("button", { name: /tailor my resume/i }).click();
  await page.waitForURL("**/app/resume/drafts/**");
  await expect(page.getByRole("heading", { name: /job requirements vs your resume/i })).toBeVisible();
  await expect(page.getByText(/your original resume is never modified/i)).toBeVisible();
  // the stack runs without an LLM key, so the draft must say so rather than inventing rewrites
  await expect(page.getByText(/ai rewriting is unavailable|no suggested changes/i).first()).toBeVisible();
});

test("resume review: a job shows fit, cited evidence and prioritised changes, and the agent page has two sidebars", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/jobs");
  await page.getByRole("article").first().getByRole("heading").getByRole("link").click();
  await page.getByRole("link", { name: /review my resume/i }).click();
  // no resume yet: the page must say so instead of inventing a review
  await expect(page.getByText(/upload a resume to get a review/i)).toBeVisible();

  await page.goto("/app/resume");
  await page.getByLabel(/upload a pdf resume/i).setInputFiles(path.join(__dirname, "fixtures", "resume.pdf"));
  await expect(page.getByText("Parsed")).toBeVisible({ timeout: 60_000 });
  await page.goto("/app/jobs");
  await page.getByRole("article").first().getByRole("heading").getByRole("link").click();
  await expect(page.getByRole("meter", { name: "Resume fit" }).first()).toBeVisible();
  await page.getByRole("link", { name: /review my resume/i }).click();
  await expect(page.getByRole("meter", { name: "Resume fit" })).toBeVisible();
  await expect(page.getByText(/not a prediction/i)).toBeVisible();
  await expect(page.getByRole("region", { name: /what to change/i })).toBeVisible();
  await expect(page.getByRole("region", { name: /requirements checked against your resume/i })).toBeVisible();

  await page.goto("/app/agent");
  await expect(page.getByRole("navigation", { name: "Main" })).toBeVisible(); // left rail
  await expect(page.getByRole("navigation", { name: /conversation history/i }).first()).toBeVisible(); // history sidebar
});

test("agent reports a missing AI provider clearly instead of failing silently", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/agent");
  await page.getByRole("textbox", { name: /message/i }).fill("find me flutter jobs");
  await page.getByRole("button", { name: /send/i }).click();
  await expect(appAlert(page)).toContainText(/not configured/i);
  await expect(page.getByRole("textbox", { name: /message/i })).toHaveValue("find me flutter jobs");
});

test("evaluation run executes in the worker and the dashboard shows real measured numbers", async ({ page }) => {
  await demoLogin(page);
  await page.goto("/app/evaluations");
  await expect(page.getByText(/no evaluation runs yet/i)).toBeVisible();
  await page.getByRole("button", { name: /run evaluation/i }).click();
  const table = page.getByRole("table", { name: /ranking methods/i });
  await expect(table).toBeVisible({ timeout: 80_000 });
  await expect(table.getByRole("row", { name: /hybrid/i })).toBeVisible();
  await expect(page.getByText(/not human-reviewed/i).first()).toBeVisible();
  await expect(page.getByText(/not a bias audit/i)).toBeVisible();
  await expect(page.getByText(/agent evaluation: skipped/i)).toBeVisible();
});
