import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  timeout: 60000,
  expect: { timeout: 15000 },
  use: {
    baseURL: process.env.LAB_PROXY || "http://127.0.0.1:5173",
    viewport: { width: 1440, height: 1000 },
  },
  workers: 1,
  projects: process.env.LAB_PROXY
    ? ["chromium", "firefox"].map((browserName) => ({
        name: browserName,
        use: { browserName },
      }))
    : [{ use: { channel: "msedge" } }],
  webServer: process.env.LAB_PROXY
    ? undefined
    : {
        command: "npm run dev -- --strictPort",
        url: "http://127.0.0.1:5173",
        reuseExistingServer: true,
      },
});
