import { expect, test } from "@playwright/test";
import { demoLogin } from "./helpers";

for (const route of ["/", "/login", "/app/dashboard", "/app/jobs", "/app/agent", "/app/profile", "/app/evaluations"]) {
  test(`no horizontal scroll on ${route} at phone width`, async ({ page }) => {
    await demoLogin(page);
    await page.goto(route);
    await page.waitForLoadState("networkidle");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(1);
  });
}
