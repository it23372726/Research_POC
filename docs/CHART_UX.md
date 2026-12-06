# Chart-first UI/UX increment

> **Status update (2026-12-07):** The user reported successful operation of this UI increment. Later replay and workspace layout changes supersede the initial toolbar organization; see REPLAY_UX.md and WORKSPACE_LAYOUT.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

## Baseline verified on target
6b5ccc2 passed 167 backend and 32 frontend tests, production compilation/build, both existing visual indices, causal visual projections, run inventory, mutation guard and saved selection. Full-history combined run remains 0e04f764717993253c60abc788743999ea180d1401311b1cdee5df104dbe103e (151 lines, 87 pivot labels). Fixed-anchor run remains 83a02e1b5862d654b0d12bab1ed498856c51bd35134d437d81ec3082a6307a18 (68 lines, 35 pivot labels). Both are reference candidates, not parity-certified. User requests TradingView-like look and operation, with no changes to structural or data logic.

## This increment
- Compact dark/light workspace, timeframe bar, chart-grid toggle, chart focus, persistent browser-local appearance, reset view to current loaded window and autoscale.
- Crosshair OHLC readout and exact integer-unit open-to-close change (not previous-close return). Candle click switches inspector tab; engine state remains at replay cutoff, not cursor time.
- Structure, Candle, Events and Data tabs. Existing diagnostics, levels, provenance and settings remain accessible. Event confirmation jump uses existing replay action. Advanced layer controls are collapsible; original toggles retained.
- Select bar in replay toolbar, then click a completed loaded bar. Cutoff moves to its opening boundary; clicked candle is the first hidden bar. Developing/unknown/future/precoverage selection rejected. All further play/step actions use existing clock, data availability and request guards. Escape cancels selection, layers or focus; no automatic play after choosing a bar.
- No manual drawings, live-market requests, strategy logic or model training. No changes to backend, candle query contract, engine/export, immutable run artifacts, reference drawing projection or dependencies. Existing Lightweight Charts navigation and bounded auto-pagination remain.

## Verification
Four new helper tests passed on isolated Node 22.16.0; tested files match staged Git blob hashes. Complete React/Lightweight Charts typecheck/build and real browser interaction not executed in this environment; target uses locked Node 24. Run from repo root:
```sh
git fetch origin
git merge --ff-only origin/engine/v12-reference
(cd frontend && npm test && npm run build)
bash scripts/dev.sh
```
Expected 36 frontend tests. Existing backend 167 test results verified before frontend-only change; no rebuild of SMC or visual indices required.

Manual acceptance: both dark/light, resize and focus, reset view after zoom/pan, hover OHLC then click candle, Structure/Events/Data tabs, event confirmation jump, layer toggle and display-start controls, select replay bar and verify selected bar hidden, advance one existing step and verify causal overlay, switch timeframe without advancing clock, settings/run selection unchanged, check identical run fingerprints before/after. Keep data-quality warnings and TradingView attribution. No claim of exact TradingView UI or full browser automation. Further visual polish depends on actual browser result; do not optimize the SMC algorithm during UI work.
