// Verify provisioned data through Grafana's authenticated, local datasource proxy.
import { chromium } from "playwright";
import { readFileSync } from "node:fs";
const password = readFileSync("../.env.backend", "utf8").match(
  /^GRAFANA_PASSWORD=([a-f0-9]+)$/m,
)?.[1];
if (!password) throw Error("Missing local Grafana credential");
const browser = await chromium.launch();
try {
  const origin = "http://127.0.0.1:53000";
  const page = await browser.newPage({
    baseURL: origin,
    viewport: { width: 1440, height: 1100 },
  });
  await page.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort(),
  );
  const login = await page.request.post("/login", {
    data: { user: "admin", password },
  });
  if (!login.ok()) throw Error("Grafana authentication failed");
  const dash = await page.request.get("/api/dashboards/uid/sentinel");
  if (!dash.ok()) throw Error("Provisioning failed");
  const { dashboard } = await dash.json();
  for (const query of [
    'up{job="sentinel"}',
    "lab_ready",
    "sum(lab_cases)",
    "lab_queue",
    "lab_streams",
  ]) {
    const r = await page.request.get(
      "/api/datasources/proxy/uid/sentinel/api/v1/query",
      { params: { query } },
    );
    if (!r.ok()) throw Error("Datasource unavailable");
    const data = (await r.json()).data.result;
    if (
      !data.length ||
      ((query.startsWith("up") || query === "lab_ready") &&
        data.some((x) => x.value[1] !== "1"))
    )
      throw Error("Missing or unhealthy series " + query);
    console.log(
      query,
      data.map((x) => x.value[1]),
    );
  }
  await page.goto("/d/sentinel/agentsentinel-lab?from=now-15m&to=now&kiosk");
  await page
    .getByText("API requests / second", { exact: true })
    .first()
    .waitFor();
  await page.locator("canvas").first().waitFor({ state: "attached" });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: "screenshots/grafana.png" });
  console.log("Rendered dashboard", dashboard.title, dashboard.panels.length);
} finally {
  await browser.close();
}
