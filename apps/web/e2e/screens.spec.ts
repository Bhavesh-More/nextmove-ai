import { test } from "@playwright/test";
import { demoLogin } from "./helpers";

// Not assertions: captures for human design review against DESIGN.md. Output: apps/web/test-results/screens/
test("capture screens", async ({ page }) => {
  await page.goto("/");
  await page.screenshot({ path: "test-results/screens/landing.png", fullPage: true });
  await page.goto("/login");
  await page.screenshot({ path: "test-results/screens/login.png", fullPage: true });
  await demoLogin(page);
  await page.goto("/app/jobs");
  await page.getByRole("article").first().waitFor();
  await page.screenshot({ path: "test-results/screens/jobs.png" });
  await page.getByRole("article").first().getByRole("heading").getByRole("link").click();
  await page.getByRole("region", { name: /why this match/i }).waitFor();
  await page.screenshot({ path: "test-results/screens/job-detail.png", fullPage: true });
});
