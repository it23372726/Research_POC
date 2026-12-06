# Stage 1B.1: first chart workspace vertical slice

## Boundary and inspection gate

Use the existing fingerprinted Stage 1A inspection configuration. Source-quality review remains open; no research-grade approval. No network market requests are made by chart or API. Never overwrite canonical data or compute engine events in the UI. Known source disagreements remain visible, not deleted. Retrospective quality annotations are separate metadata, not historical model features.

## Transport

FastAPI GET /api/metadata exposes symbol, UTC coverage, explicit fingerprints, aggregation version, quality status and integer scales (no private filesystem paths). GET /api/candles uses the established HistoryStore open-time half-open range, mandatory as-of cutoff, page direction/cursor and page size capped at 5000. Default for inspection includes closed incomplete candles, flagged in the UI. Wire prices, volumes and trade counts are decimal strings to avoid JavaScript integer precision loss; safe timestamps/counts remain integers. Backend errors are sanitized in HTTP responses. Loopback bind and trusted-host check; Vite proxies relative /api calls. No authentication or remote exposure. Restart the API when local configuration changes.

## UI

React/TypeScript with Lightweight Charts v5. Candles and volume, display interval selection, bounded pages with manual earlier/later controls, pan/zoom within page, click inspector, UTC cutoff jump and 15m steps independent of display interval. Initial view latest completed dataset page. Reference start button selects May 1 2024 UTC for inspection only, not engine initialization. Quality colors prioritize disputed, unverified, incomplete, inactive. Zero-trade prices are carried observations. Inspector displays actual source-minute provenance (not tick times). No stale response is intentionally shown under a changed cutoff; page identity and availability are checked again in the client. No partial-candle reconstruction. No automatic structural calculations.

## Validation

Six synthetic FastAPI transport tests passed locally under Python 3.13.5 with FastAPI 0.128.2 and httpx 0.28.1. Six pure frontend model tests passed on Node 22.16.0 with type stripping; model.ts passed strict tsc checking. Exact Git blob hashes checked for these four files. The remaining full target Python suite (103 tests), direct configured API smoke test, dependency resolution, frontend build and browser interaction are not verified in this environment. Run scripts/verify-workspace.sh, then scripts/dev.sh. Manual browser checklist: view nine timeframes; pan/zoom; earlier/later pages; click candle and inspect exact values; jump to 2024-05-01 00:00 UTC and step to 00:15; switch 4h and ensure the in-progress candle remains hidden; inspect Oct 28 2024 20:00–Oct 29 00:00 UTC and check the source flag. Check browser console for errors.

## Deferred within Stage 1B

Smooth infinite-scroll prefetch and viewport preservation across pages; drawing toolbar/persistence; richer chart settings and keyboard controls; replay autoplay and developing-candle reconstruction; browser E2E tests; polished multi-panel workflow. Engine registry, events, settings and comparison require Stage 1C onward. This first vertical slice uses React state and custom CSS rather than introducing Zustand/TanStack Query/Tailwind/shadcn prematurely; introduce them when state and UI complexity justify it. Backend FastAPI dependencies and frontend npm lock must be resolved and reviewed on target before final reproducibility. No new raw dataset.

## Initial target rendering and dependency lock checkpoint
User screenshot confirms real-data browser chart, 1500 15m candles, volume, inspector and dataset-end UTC cutoff. This is not proof of all browser interactions or successful full test/build run. Uploaded Python and npm locks reviewed for exact direct pins and public registry sources, and committed byte-identically. Verification script now uses locked sync and npm ci, no automatic lock regeneration. Full target test/build output and manual interaction checks remain pending.

## Navigation/replay refinement
Target initial workspace evidence: 103 backend tests, 6 frontend tests, all nine real API pages, 15m and 4h replay boundaries, disputed flag and production build passed. Browser logs confirm successful requests for date jumps, replay steps and forward/backward paging. Two 404s were unrelated root and /json/version requests.

Rolling window extends by exclusive cursor at the visible edge, 1500 candles per fetch, maximum 4500 retained, trimming the opposite edge. Each page is checked against interval, cutoff and dataset/quality identities. Chart instance is retained within the same query scope; common visible timestamp anchors adjust the logical viewport after window changes. Manual page jumps remain available. Edge fetch errors retain the valid chart and stop automatic retries until cleared. A new timeframe, cutoff or manual page cancels the old edge request and hides old data. Playback uses a response-gated timeout (1, 2 or 4 steps/s nominal), stops at end or on error, and steps 15m independent of display interval. Space toggles play/pause; brackets step backward/forward outside interactive controls. Playback still reloads the latest bounded page each step; no developing candles. Display-only preferences (volume, inspector, density, speed) use browser localStorage, independent of data and research settings. Seven new helper tests passed in isolated Node 22.16.0; actual React integration, type/build checks and interactive edge cases pending on target Mac. Run npm test and npm run build, then dev script. No new dependencies.
