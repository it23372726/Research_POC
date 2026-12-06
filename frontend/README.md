# Stage 1B: market workspace (first vertical slice)

React / TypeScript / Vite / Lightweight Charts v5, backed by the local read-only FastAPI inspection service. No market-engine logic in the browser.

From repository root, after pulling the chart-workspace branch:

```sh
bash scripts/verify-workspace.sh
bash scripts/dev.sh
```

Open http://127.0.0.1:5173. Requires existing geometry-verified config/dataset.local.json from the Stage 1A checkpoint. The verify script resolves the new backend and frontend dependency locks on the target machine; review and commit both locks before treating the environment as reproducible. The dev script binds services to loopback only; no remote access/authentication. Stop with Ctrl-C.

The first slice supports nine timeframes, 1500-candle pages, chart pan/zoom within a page, earlier/later page navigation, candlesticks and volume, exact-value inspection, provenance/quality flags, UTC jump and 15m cutoff steps independent of display timeframe. The frontend aborts stale requests and hides previous pages when a new cutoff is selected. Stored developing candles are excluded. Chart rendering converts exact scaled strings to numbers only for plotting; the inspector displays exact quantities.

See [workspace specification](../docs/CHART_WORKSPACE.md). Browser rendering, package resolution and real-data integration require target verification. Chart technology: TradingView Lightweight Charts, Apache-2.0; attribution link and logo retained.
