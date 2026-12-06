# Smooth historical replay and chart navigation

> **Status update (2026-12-07):** User confirmed smooth replay worked on the target after 0a68ad2. The subsequent layout change reorganized controls without changing replay frame/viewport implementation. Raw latest full test transcript not captured. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

User reported previous chart-first checkpoint running correctly and replay flickering/recentering on each step. Root cause: the old request lifecycle cleared overlays/developing data between responses, discarded expanded windows per cutoff, prohibited edge loading while playing, and replaced full chart series each time.

## Changes (frontend only)
- A frame contains the checked closed page, optional checked developing candle and checked engine response, all for one cutoff, selector and view scope. Commit together. While advancing, retain the previous coherent frame and show its actual cutoff plus loading status. On rewind or incompatible scope, reject stale frames immediately; never show future bars or state. Failed requests stop autoplay and retain a safe frame if available; explicit retry.
- Replay retains the current loaded window and viewport. Previous confirmed immutable rows may be retained only with matching data/quality identity; new validated rows win in overlap. Bounded 4500-row cache, batched pruning leaves append headroom; viewport anchor prevents eviction of viewed history when possible. Detached and explicit historical windows remain inspectable as the clock advances, with later edge load enabled. Never synthesize missing rows or stitch disjoint windows. Explicit Follow replay/Latest returns to newest cutoff and resets the view. Auto follow translates existing zoom range only near the right edge; panning away detaches. Earlier/later manual navigation and automatic edge fetches are allowed during playback, with the clock waiting for a complete frame/edge response. No future prefetch, clock/step/availability rules changed.
- Chart instance retained for compatible forward replay frames; append/update only changed last or new candles and volume points via series.update. Full replacement reserved for prepend, trim, rewind, disjoint windows or older-value changes. Unchanged series skip redraw. Synchronous chart layout effects apply frame changes before paint; avoid repeated visible-range writes. Explicit seeks, rewind, timeframe or engine changes may replace chart/window. No claim of constant frame rate; network and local data latency still determine effective playback speed.
- Resizable inspector divider with keyboard arrows, browser-local width preferences and mobile stacking; stable footer/header height for loading/developing state. Structural label collision avoidance only changes text placement: active levels prioritized, dense labels can move or be suppressed when there is no room; line geometry, exact source timestamps, prices and event/level records remain unchanged. Zoom in or inspect Events to see exact details.
- No backend, engine, exports, reference visual projection data, candle validators, dependencies, run settings or dataset changes. No algorithm improvements.

## Verification
12 new pure helper tests passed in isolated Node 22.16.0; all three helper/test file hashes match the staged Git blobs. Previous user confirmed frontend checkpoint ran successfully. Full React typecheck, production build, browser interaction and visual smoothness are not verified in this environment. Target expected 48 frontend tests; previous 167 backend tests unaffected.

From root:
```sh
git fetch origin
git merge --ff-only origin/engine/v12-reference
(cd frontend && npm test && npm run build)
bash scripts/dev.sh
```

Manual browser acceptance: jump to a historical period, select 15m and play at 4x; check no overlay clearing or canvas reinitialization while new frames load. Drag left and zoom while replay continues; verify viewed bars stay stable, older history loads and clock keeps advancing when requests complete. Follow replay returns to current cutoff, preserving normal follow behavior. Test 1m steps on 15m/4h display (developing candle), pause/step, rewind (no future observations), change display timeframe (clock unchanged), resize panel, zoom dense labels, settings/run fingerprints unchanged. If browser still flickers, inspect browser console/network timing and actual screen recording rather than asserting visual success. Final Pine parity and research acceptance remain pending.
