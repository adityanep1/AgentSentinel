import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("keyboard, interrupted readiness and expired credentials", async ({
  page,
}) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Username")).toBeFocused();
  const contrast = await page
    .locator("form p")
    .first()
    .evaluate((element) => {
      function luminance(color) {
        const channels = color
          .match(/\d+/g)
          .slice(0, 3)
          .map(Number)
          .map((n) => n / 255)
          .map((n) =>
            n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4,
          );
        return (
          channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
        );
      }
      return (
        (luminance(window.getComputedStyle(element).color) + 0.05) /
        (luminance(
          window.getComputedStyle(document.documentElement).backgroundColor,
        ) +
          0.05)
      );
    });
  expect(contrast).toBeGreaterThanOrEqual(4.5);
  await page.getByText("Create account").click();
  await page
    .getByLabel("Username")
    .fill("lab" + randomUUID().replaceAll("-", ""));
  await page.getByLabel("Password").fill(randomUUID());
  await page.route("**/api/v1/ready", (route) => route.abort());
  await page.keyboard.press("Enter");
  await expect(page.getByText("API offline")).toBeVisible();
  await page.route("**/api/v1/experiments?limit=11*", (route) =>
    route.fulfill({ status: 401 }),
  );
  await page.getByRole("link", { name: "Experiments", exact: true }).click();
  await expect(page.getByText(/session expired/)).toBeVisible();
});
