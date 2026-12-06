# Stage 1B: market workspace (first vertical slice)

React / TypeScript / Vite / Lightweight Charts v5, backed by the local read-only FastAPI inspection service. No market-engine logic in the browser.

From repository root, after pulling the chart-workspace branch:

```sh
bash scripts/verify-workspace.sh
bash scripts/dev.sh
```

Open http://127.0.0.1:5173. Requires existing geometry-verified config/dataset.local.json from the Stage 1A checkpoint. The reviewed backend and frontend locks are committed. The verify script uses locked synchronization and npm ci. The dev script binds services to loopback only; no remote access/authentication. Stop with Ctrl-C.

The first slice supports nine timeframes, 1500-candle pages, chart pan/zoom within a page, earlier/later page navigation, candlesticks and volume, exact-value inspection, provenance/quality flags, UTC jump and 15m cutoff steps independent of display timeframe. The frontend aborts stale requests and hides previous pages when a new cutoff is selected. Stored developing candles are excluded. Chart rendering converts exact scaled strings to numbers only for plotting; the inspector displays exact quantities.

See [workspace specification](../docs/CHART_WORKSPACE.md). Target screenshot confirms initial real-data browser rendering. Full test output and interaction checklist remain pending. Chart technology: TradingView Lightweight Charts, Apache-2.0; attribution link and logo retained.

Navigation refinement: pan near the loaded edge to fetch the adjacent page while retaining at most 4500 candles. Earlier/Later buttons still jump pages. Volume/Inspector and density controls are persisted in local browser storage. Play/pause runs on the 15m decision grid, with 1x/2x/4x speed and bracket/space shortcuts. No partial candle reconstruction. Target browser interaction pending for this increment.

Manual drawing tools: horizontal price level (one click), trendline or rectangle (two different candle clicks), Cancel, annotation list with hide/show/delete. Browser-local dataset/timeframe scoped storage, creation-cutoff filter in replay. Drawings do not alter data; two-anchor shapes require both candles loaded. No dependency changes. See CHART_WORKSPACE.md for the target verification checklist.

## Current focused research workspace
Manual drawing tools are no longer part of the active interface. For causal developing candles, replay clock controls and explicitly non-SMC diagnostic engine overlays, use `bash scripts/verify-engine-workspace.sh` then `bash scripts/dev.sh` from the repository root. See [engine foundation](../docs/ENGINE_FOUNDATION.md). This supersedes earlier manual-drawing and completed-only replay descriptions. Actual V12.1.3 SMC remains a separate reference-port stage.

## Reference candidate development
The first 15M V12.1.3 candidate is on engine/v12-reference. Run `bash scripts/verify-reference-workspace.sh` then `bash scripts/dev.sh` from root. See [reference candidate](../docs/REFERENCE15.md). Candidate only: 4H structure and TradingView parity remain pending.
