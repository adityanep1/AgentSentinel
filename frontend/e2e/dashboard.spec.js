import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("offline research workflow", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Create account").click();
  await page
    .getByLabel("Username")
    .fill("lab" + randomUUID().replaceAll("-", ""));
  await page.getByLabel("Password").fill(randomUUID());
  await page.getByRole("button", { name: "Register" }).click();
  await expect(page.getByText("No experiments yet")).toBeVisible();
  for (const profile of ["standard", "strict"]) {
    await page.getByText("New experiment").first().click();
    await page.getByLabel("Policy profile").selectOption(profile);
    await page.getByLabel("allowed", { exact: true }).uncheck();
    await page.getByLabel("allowed", { exact: true }).check();
    const stream = page.waitForResponse((r) => r.url().endsWith("/stream"));
    await page.getByText("Run experiment").click();
    expect((await stream).status()).toBe(200);
    await expect(page.getByText("24 / 24 cases")).toBeVisible();
    await expect(page.getByText("allowed", { exact: true })).toBeVisible();
    if (profile === "strict") {
      for (const format of ["JSON", "CSV"]) {
        const download = page.waitForEvent("download");
        await page.getByRole("button", { name: format }).click();
        const file = await download;
        expect(
          file.suggestedFilename().endsWith(format.toLowerCase()),
        ).toBeTruthy();
        expect(await file.failure()).toBeNull();
      }
      await page.getByRole("link", { name: "allowed", exact: true }).click();
      await expect(page.getByText("Sanitized arguments")).toBeVisible();
      await page
        .getByRole("combobox", { name: /Decision/ })
        .selectOption("ALLOW");
      await expect(page.getByText("Step 1 · email.read")).toBeVisible();
      await page.screenshot({ path: "screenshots/trace.png", fullPage: true });
      await page.getByRole("link", { name: "Compare" }).click();
      await expect(page.getByText("Utility regressions")).toBeVisible();
      await expect(page.getByText(/empty_search, .*search/)).toBeVisible();
      await page.screenshot({
        path: "screenshots/comparison.png",
        fullPage: true,
      });
    }
    await page.getByText("Overview", { exact: true }).first().click();
  }
  await expect(page.getByText("Attack prevention")).toBeVisible();
  await page.screenshot({ path: "screenshots/overview.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    390,
  );
  await page.screenshot({ path: "screenshots/mobile.png", fullPage: true });
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("link", { name: "Scenario library" }).click();
  await expect(
    page.getByText("Evidence diagnostic", { exact: true }),
  ).toHaveCount(2);
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});
