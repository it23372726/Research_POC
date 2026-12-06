# Project status

Stage 0 and Stage 1A inspection foundation verified; research-grade source review remains open. Chart/replay/diagnostic baseline verified at c07f274 on feature/chart-workspace. Current development branch engine/v12-reference.

## Verified target workspace
User terminal log: 113 backend tests, 24 frontend tests, production build (319 ms), all nine API checks, 15m and 4h completed/developing separation, diagnostic artifact reproducibility and both as-of projection checks passed. 394 HTTP 200 responses. Diagnostic range: 317 events/672 snapshots; diagnostic close: 712/672. Screenshot confirms cross-timeframe engine rendering and no manual drawing controls. Automatic scrolling cursor requests not observed; interaction remains unverified. Dataset remains provisional (197 disputed minutes); no model approval.

## V12.1.3 candidate increment
- Actual 15m scale/DC/parser candidate implemented from exact original Pine source (see docs/REFERENCE15.md).
- 15 isolated backend tests passed; six frontend replay-model tests passed including one new test. Tested blobs match staged source.
- May 2024 independent raw-data run: 2976 candles, 247 pivots, 29 events (12 BOS, 4 CHoCH, 3 Failed CHoCH, 7 bootstrap, 3 priming reset); independent 672-candle prefix equality. Trial tick 0.10 USDT, not reference-verified.
- Candidate trace artifacts, read-only as-of transport, active levels, structural lines, exact inspector provenance integrated. Full target build/publication/browser pending; expected 128 backend and 25 frontend tests.
- 4h volatility implemented, 4h Goal 1 structural parser not implemented. No Pine parity claim, no research acceptance.

## Next
Run consolidated reference workspace verification on Mac, inspect 15m candidate output and compare against Pine. Obtain separate V12.1.3 specification if needed. Port external Goal 1 state machine after internal reference validation and inspect known lifecycle issues separately. No further manual drawing development, no Goal 2, strategies or ML.
