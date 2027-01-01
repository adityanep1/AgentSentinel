# AgentSentinel security dashboard

Start the [local Compose stack](../docs/BACKEND.md) with the app profile. Use Node 22.18 and npm 10.9 from this directory.

```powershell
npm.cmd ci
npm.cmd run dev
```

Open http://127.0.0.1:5173. The development proxy forwards /api/ to 127.0.0.1:58000. VITE_API_BASE defaults to /api/v1 and accepts a same-origin version path. No environment file is required. The lockfile uses the repository-local npm peer resolution setting with explicit test peers.

Register a synthetic account. Page refresh signs you out. Run the default suite once with standard and once with strict. Use the same selection to compare. Each run queues a real offline experiment. The default 24 scenarios exclude the two evidence diagnostics. Inconclusive evidence is labeled separately from execution status. Timing includes local runtime variation.

## Implementation

- src/App.jsx controls client authentication, memory-only session expiry, navigation and protected routes. src/components contains reusable controls and a local JavaScript shadcn-style Button using Radix Slot and CVA.
- src/services/api.js sends authenticated JSON, downloads and streaming requests. It handles 401, 403, 404, 409, 422 and unavailable services without rendering raw responses. TanStack Query owns reads. A stream reconnect sends Last-Event-ID, ignores duplicates and refreshes persisted state. Navigation aborts the subscription.
- src/pages/Experiments.jsx presents the latest completed report among the 100 most recent experiments, status distribution for that window, case activity, paginated history, setup, lifecycle controls and case outcomes.
- src/pages/Research.jsx pairs server-provided scenario and policy IDs with reviewed local descriptions. Update these descriptions when the catalog changes. This UI cannot grant permissions. Comparison and trace selectors can load older runs. Open a case from experiment details for its trace. Export JSON or CSV from completed experiment details.
- [Backend routes](../docs/BACKEND.md) supply all reports, metrics, decisions and regressions. Only scripted execution is supported. The model selector reflects that restriction.

## Verification

```powershell
npm.cmd test
npm.cmd run build
npm.cmd run e2e
```

Playwright launches installed Microsoft Edge and starts or reuses Vite on port 5173. It creates synthetic lab records that persist. It saves ignored screenshots under screenshots/. The tests exercise the real API. Component tests cover mocked failure, interruption and cancellation paths. The static build is under dist/ and needs a same-origin API proxy and SPA routing. No deployment is configured.
