import type { Page } from "@playwright/test";

export const uniqueEmail = () => `e2e-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`;

export async function demoLogin(page: Page, email = uniqueEmail()) {
  await page.goto("/login");
  await page.getByLabel("Demo email").fill(email);
  await page.getByRole("button", { name: /continue with demo access/i }).click();
  await page.waitForURL("**/app/dashboard");
  return email;
}

/** App alerts only (Next.js also renders a role=alert route announcer). */
export const appAlert = (page: Page) => page.locator("[role=alert]:not(#__next-route-announcer__)");
