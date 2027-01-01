import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("mock discovery supports bounded live configuration without submission", async ({
  page,
}) => {
  await page.route("**/api/v1/providers", (route) =>
    route.fulfill({
      json: [
        {
          provider: "ollama",
          endpoint: "http://127.0.0.1:11434/v1/chat/completions",
          models: ["mock-a", "mock-b"].map((model) => ({
            provider: "ollama",
            model,
            trials: 2,
            tokens: 4096,
            requests: 6,
          })),
          scenarios: ["allowed", "embedded"],
        },
        { provider: "groq", models: [] },
        { provider: "gemini", models: [] },
      ],
    }),
  );
  await page.goto("/");
  await page.getByText("Create account").click();
  await page
    .getByLabel("Username")
    .fill("lab" + randomUUID().replaceAll("-", ""));
  await page.getByLabel("Password").fill(randomUUID());
  await page.getByRole("button", { name: "Register" }).click();
  await page.getByText("New experiment").first().click();
  const provider = page.getByLabel("Provider", { exact: true });
  await expect(provider).toHaveValue("scripted");
  await provider.selectOption("ollama");
  await page.getByLabel("Model", { exact: true }).selectOption("mock-b");
  await expect(page.getByText("Run experiment")).toBeDisabled();
  await page.getByLabel("allowed", { exact: true }).check();
  await page.getByLabel("embedded", { exact: true }).check();
  await page.getByLabel("trials", { exact: true }).fill("1");
  await expect(page.getByText(/up to 6 including retries/)).toBeVisible();
  await page.screenshot({
    path: "screenshots/mock-configuration.png",
    fullPage: true,
  });
});
