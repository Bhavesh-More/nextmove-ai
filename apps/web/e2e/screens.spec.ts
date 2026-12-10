import { test } from "@playwright/test";
import path from "node:path";
import { demoLogin } from "./helpers";

// Not assertions: captures for human design review against DESIGN.md. Output: apps/web/test-results/screens/<project>/
test("capture screens", async ({ page }, info) => {
  test.setTimeout(240_000);
  const dir = `test-results/screens/${info.project.name}`;
  const shot = async (name: string, full = true) => {
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(400);
    await page.screenshot({ path: `${dir}/${name}.png`, fullPage: full });
  };
  await page.goto("/");
  await shot("01-landing");
  await page.goto("/login");
  await shot("02-login");
  await page.goto("/signup");
  await shot("03-signup");
  await demoLogin(page);
  await shot("04-dashboard-empty");

  await page.goto("/app/resume");
  await page.getByLabel(/upload a pdf resume/i).setInputFiles(path.join(__dirname, "fixtures", "resume.pdf"));
  await page.getByText("Parsed").waitFor({ timeout: 60_000 });
  await shot("05-resume");
  await page.goto("/app/profile");
  await page.getByLabel("Experience level").selectOption("junior");
  await page.locator("label", { hasText: "Remote" }).click();
  await page.getByRole("button", { name: /save preferences/i }).click();
  await page.getByText("Preferences saved").waitFor();
  await shot("06-profile");
  await page.goto("/app/dashboard");
  await page.getByText("Recommended jobs").waitFor();
  await page.waitForTimeout(1500);
  await shot("07-dashboard");

  await page.goto("/app/jobs");
  await page.getByRole("article").first().waitFor();
  await shot("08-jobs");
  await page.getByRole("article").first().getByRole("heading").getByRole("link").click();
  await page.getByRole("region", { name: /why this match/i }).waitFor();
  await shot("09-job-detail");
  await page.getByRole("button", { name: /save job/i }).click();
  await page.getByRole("button", { name: /tailor my resume/i }).click();
  await page.waitForURL("**/app/resume/drafts/**");
  await page.getByRole("heading", { name: /evidenced in your resume/i }).waitFor();
  await shot("10-draft-review");
  await page.goto("/app/saved");
  await page.getByRole("article").first().waitFor();
  await shot("11-saved");
  await page.goto("/app/agent");
  await shot("12-agent");
  await page.goto("/app/evaluations");
  await page.getByRole("button", { name: /run evaluation/i }).click();
  await page.getByRole("table", { name: /ranking methods/i }).waitFor({ timeout: 90_000 });
  await shot("13-evaluations");
});
