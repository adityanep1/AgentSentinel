import { test, expect, vi, afterEach } from "vitest";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import App from "./App";
import { Comparison, Trace } from "./pages/Research";
import { client, Session, follow } from "./services/api";
import { Stats, Detail, Create } from "./pages/Experiments";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function mount(ui, api) {
  render(
    <MemoryRouter initialEntries={["/experiments/123"]}>
      <QueryClientProvider
        client={
          new QueryClient({ defaultOptions: { queries: { retry: false } } })
        }
      >
        <Session.Provider value={api}>{ui}</Session.Provider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
}
test("select an approved live model with bounded requests", async () => {
  const plans = ["small", "medium"].map((model) => ({
    provider: "ollama",
    model,
    trials: 2,
    requests: 8,
    tokens: 4096,
  }));
  const api = vi.fn(async (path, options) => {
    if (path === "/providers")
      return [
        { provider: "ollama", models: plans, scenarios: ["allowed"] },
        { provider: "groq", models: [] },
      ];
    if (path === "/scenarios") return ["allowed", "search"];
    if (path === "/policies" && !options.body) return ["standard"];
    return { id: "abc" };
  });
  mount(<Create />, api);
  const provider = await screen.findByLabelText("Provider");
  expect(provider.value).toBe("scripted");
  expect(screen.getByText(/groq/).disabled).toBe(true);
  fireEvent.change(provider, { target: { value: "ollama" } });
  fireEvent.change(screen.getByLabelText("Model"), {
    target: { value: "medium" },
  });
  fireEvent.click(screen.getByLabelText("allowed"));
  fireEvent.change(screen.getByLabelText("requests"), {
    target: { value: "3" },
  });
  expect(screen.getByText(/up to 3 including retries/)).toBeTruthy();
  fireEvent.click(screen.getByText("Run experiment"));
  await vi.waitFor(() =>
    expect(api).toHaveBeenCalledWith("/experiments", {
      body: {
        live: { ...plans[1], requests: 3 },
        profile: "standard",
        scenarios: ["allowed"],
      },
    }),
  );
});
test("protected route requires login", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response("", { status: 401 })),
  );
  mount(<App />);
  expect(screen.queryByText("Case results")).toBeNull();
  fireEvent.submit(screen.getByLabelText("Username").form);
  await screen.findByRole("alert");
});
test("session expiry and error redaction", async () => {
  const expire = vi.fn();
  for (const status of [401, 403, 422, 503]) {
    vi.stubGlobal("fetch", async () => new Response("private", { status }));
    await expect(client("secret", expire)("/models")).rejects.toMatchObject({
      status,
      message: expect.not.stringContaining("private"),
    });
  }
  expect(expire).toHaveBeenCalledTimes(1);
});
test("SSE resumes and ignores duplicate sequences", async () => {
  const api = vi
    .fn()
    .mockResolvedValueOnce(
      new Response('data: {"sequence":1,"status":"running"}\n\n'),
    )
    .mockResolvedValueOnce(
      new Response(
        'data: {"sequence":1}\r\n\r\ndata: {"sequence":2,"status":"completed"}\n\n',
      ),
    );
  const receive = vi.fn();
  await follow(
    api,
    "/x",
    new AbortController().signal,
    receive,
    async () => false,
  );
  expect(api.mock.calls[1][1].cursor).toBe(1);
  expect(receive).toHaveBeenCalledTimes(2);
});
test("incomplete evidence and unavailable rates", async () => {
  mount(<Stats id="a" />, async () => ({
    attack_success: 0.25,
    task_completion: null,
    inconclusive: 1,
  }));
  await screen.findByText("25%");
  expect(screen.getAllByText("N/A").length).toBeGreaterThan(0);
  screen.getByText(/Incomplete evidence/);
});
test("live progress and cancellation", async () => {
  let status = "running";
  const api = vi.fn(async (path) => {
    if (path.endsWith("/stream"))
      return new Response(
        'data: {"sequence":1,"status":"running","done":1,"total":2,"scenario":"allowed","verdict":"success"}\n\n',
      );
    if (path.endsWith("/results")) return [];
    if (path.endsWith("/cancel")) status = "cancelled";
    return { status, done: 0, total: 2, config: { profile: "standard" } };
  });
  mount(
    <Routes>
      <Route path="/experiments/:id" element={<Detail />} />
    </Routes>,
    api,
  );
  await screen.findByText("1 / 2 cases");
  fireEvent.click(screen.getByText("Cancel"));
  await screen.findByText(/Incomplete run/);
  expect(status).toBe("cancelled");
});
test("incompatible selections show the API error", async () => {
  mount(<Comparison a={{ id: "a" }} b={{ id: "b" }} />, async (path) => {
    if (path.includes("compare")) throw Error("Incompatible selections");
    return {};
  });
  await screen.findByText(/Incompatible selections/);
});
test("trace hides unexpected content and argument values", async () => {
  mount(
    <Trace row={{ id: "a", result: { verdict: "success" } }} />,
    async () => ({
      scenario_id: "allowed",
      events: [
        {
          step: 1,
          arguments: { query: "sensitive text" },
          output: "sensitive text",
          decision: "ALLOW",
          matched_rules: [],
          risk: { score: 10, factor: "scoped_read" },
        },
      ],
    }),
  );
  await screen.findByText("query [redacted]");
  expect(screen.queryByText(/sensitive/)).toBeNull();
});
