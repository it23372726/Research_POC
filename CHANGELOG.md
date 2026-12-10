# Changelog

## 2026-12-07 — documentation and roadmap checkpoint
- User confirmed latest toolbar/settings interface and previous smooth replay work; screenshot confirms 1D combined CHoCH-only display at historical cutoff. No new exact algorithm parity evidence.
- Consolidated master tracker from POC through source/reference acceptance, later approved engine improvements, analysed dataset, strategy execution datasets and ML-ready release.
- Updated README, current status, architecture, data policy, frontend guide and historical checkpoint notes. Older entries remain as originally recorded.
- No runtime changes, dependencies, data rebuild, strategy implementation or training approval. Latest UI raw full-suite transcript not inspected in this checkpoint.

## Workspace layout and settings
- Grouped top toolbar, timeframe and engine menus, chart navigation strip, collapsible replay dock, categorized display settings and organized engine-run dialog. Native accessible controls; no changes to SMC, chart data, replay frame implementation or dependencies.
- Three isolated layout tests passed; full target build and browser verification pending.

## Smooth replay workspace
- Commit coherent validated display frames; retain safe previous cutoff while loading, incrementally update candles and volume, preserve panned viewport with explicit follow/detach, bounded history and edge loading during playback.
- Resizable inspector and collision-aware structural label placement; backend, SMC rules and data identity untouched. Twelve helper tests passed; target browser/build pending.

## Chart-first workspace UX
- Compact chart-first layout, light/dark appearance, grid, focus and reset, crosshair OHLC, tabbed inspector and click-to-start causal replay.
- Frontend presentation only; backend and reference semantics unchanged. Four isolated UI helper tests passed; full target verification pending.

## Reference visual workspace and run management
- Added read-only historical level lifecycle and confirmed pivot/candidate label projection, display filters, state dashboard, graphical original parameters and explicit localhost run management.
- Preserved existing algorithm/export code and immutable SMC run identities. New verification pending on target; no parity or research acceptance claim.

## Primary Goal 1 combined candidate
- Recorded verified 247600-state 15m-only full-history export and chart.
- Added hybrid and CHoCH-only Primary controller, shared evidence, completed 4h event priority and provenance.
- Added separate combined Parquet dataset and chart selector; prior outputs unchanged. New tests and target real-data execution pending. No research acceptance.

## Full-history analysed candidate dataset
- Added bounded monthly typed state/event/pivot Parquet export and separate initialization profiles.
- Added fingerprinted full-history as-of chart projection and independent prefix replay check.
- Recorded target May reference verification; full-history candidate execution pending. No 4h structural parser, strategy or ML work.

## V12.1.3 15M candidate
- Recorded verified replay/diagnostic workspace on target (113 backend, 24 frontend tests).
- Ported 15m volatility, DC and internal structural state candidate with separate fixed-anchor artifacts and chart overlays.
- Independent May 2024 raw trace and 15 isolated backend tests passed; frontend replay checks passed. Target full build and Pine parity pending; 4h structural parser not implemented.

## Unreleased (focused replay and engine foundation)
- Removed manual drawing controls from active workspace; preserved legacy source/storage.
- Added causal developing-candle endpoint and independent replay clock steps.
- Added independent 15m/4h engine contracts, coordinator, two explicitly non-SMC diagnostic runs, as-of transport and chart overlays.
- Ten isolated backend and five frontend model tests passed. Full target integration pending; no new dependencies or datasets.

## Unreleased (Stage 1B manual drawing tools)
- Recorded target 13-test/build success and playback screenshot; automatic cursor loading interaction remains pending.
- Added horizontal levels, trendlines, rectangles via candlestick series primitive, with manual annotation list and visibility/deletion controls.
- Store manual drawings by dataset identity in browser localStorage; filter by timeframe and replay creation cutoff. No candle modification or autoscale contribution.
- Improved edge selection when only one direction is available.
- Six new isolated drawing-model tests passed and helper TypeScript check succeeded; actual UI build and primitive rendering pending target. No new dependencies.

## Unreleased (Stage 1B navigation/replay)
- Recorded target full verification of the initial workspace: 103 backend tests, six frontend tests, real API smoke checks and production build.
- Added bounded bidirectional rolling history, timestamp-based logical viewport restoration and stale edge-request cancellation.
- Added response-gated replay playback, keyboard controls and persistent presentation preferences.
- Seven additional isolated frontend tests passed; target build and browser interaction pending. No dependency or dataset change.

## Stage 1B.1 dependency checkpoint
- Reviewed and committed exact target-generated Python and npm locks.
- Recorded initial real-data browser render from user screenshot; full target test/build output and interaction checks still pending.
- Verification now uses locked sync and npm ci.

## Unreleased (Stage 1B.1)
- Added read-only local FastAPI transport and React/TypeScript candlestick/volume workspace.
- Added bounded paging, UTC replay cutoff steps, exact quantities and provenance/quality inspector.
- Added six passing isolated API and six passing frontend model tests; target lock generation, full integration and browser verification pending.

## Stage 1A inspection checkpoint
- Target Mac verified 97 tests, reproducible V2 identity, 765 partition checks, both reference sets and local configuration.
- Direct source review found 197 disputed minutes in five inactive runs. Freeze inspection data, preserve source flags; research acceptance remains open.

## Unreleased (Stage 1A batched v2 checkpoint)
- Added versioned trade-aware OHLC and wick provenance, preserving v1 reproducibility and all coverage/activity fields.
- Verified full raw logical aggregation for v1 and v2; v2 matched 42 original and 41 additional reference candles.
- Added consolidated build/reuse, partition verification, reference checks, benchmarks and full zero-trade-run direct source-quality audit.
- Added source disagreement classifications at 1m/15m/4h, immutable-by-convention evidence reports and persistent local inspection configuration.
- Added 19 tests; seven geometry tests passed in isolation, remaining 12 and target full batch pending.
- Preserved raw and canonical data; source discrepancies remain unresolved.

## Unreleased (Stage 1A.7 discrepancy review)
- Recorded Mac results: 65 tests, all 765 partition checks, 41/42 OHLC matches and 42/42 activity and constituent matches.
- Independently reproduced a zero-trade carry-price discrepancy in the early 2019 4h history.
- Added read-only full-history zero-trade diagnostic and five passing isolated unit tests. Target integration pending. No aggregation policy change.

## Unreleased (Stage 1A.7)
- Added 42 Binance higher-timeframe reference fingerprints covering all eight derived intervals.
- Added offline sample comparison, independent minute reducer, full published partition verification and warm query benchmarks.
- Added eight synthetic verification tests, passed in isolation; real-data validation pending.
- Recorded successful Mac historical query smoke check.

## Unreleased (Stage 1A.6)
- Added manifest-bound historical query service with explicit dataset fingerprints and as-of cutoff.
- Added partition pruning, forward/backward keyset pagination, page limits and closed/complete filtering.
- Added 12 new query tests: 11 passed with synthetic fixtures, actual Polars query test skipped in isolated Linux.
- Recorded successful target Mac aggregation builds and stable derived fingerprint.
- Target Mac subsequently passed all 57 unit tests; real-data query smoke check pending shell configuration.
- Committed the exact user-generated Python dependency lock after review.

## Unreleased (Stage 1A.5)
- Added single-pass deterministic UTC aggregation for eight derived timeframes.
- Preserved exact wick-source minute timestamps, observed counts and closed/complete flags.
- Added versioned monthly derived Parquet publication, verified parent identity and reuse.
- Added 15 new tests: 14 passed in isolation, real Parquet test skipped; target Mac subsequently verified all 45 tests and both derived builds.

## Unreleased (Stage 1A.4)
- Added monthly canonical Parquet builder and exact Int64 schema.
- Added logical row digests, provenance-bound dataset fingerprint and physical partition hashes.
- Added staged publication and verified reuse; no gap filling.
- Pinned Polars 1.35.2. Target Mac verified all 30 tests, full 85-partition build and identical fingerprint on reuse. uv.lock subsequently reviewed and committed.

## Unreleased (Stage 1A.3)
- Added strict source inventory, verified CSV and JSON adapters, gap audit and provenance.
- Target Mac verified 23 tests and full baseline coverage.

## Unreleased (Stage 1A.2)
- Added exact scaled integer candle contract, precision audit and 10 domain tests.

## 0.1.0 (bootstrap)
- Initialized repository, architecture, policies and runtime pins.

## Experimental swing research checkpoint
- Add independent threshold-magnitude-free geometric nested swing study and close-confirmation variant, 13 isolated tests, and local read-only visual comparison report. Separate experimental branch; original engine untouched. Full Mac and real-data browser verification pending.

## Experimental swing checkpoint 2
- Add alternating candle-relationship swing candidate and v2 comparison study; raw hierarchy unchanged. 10 isolated tests passed; target verification pending. No changes to reference SMC or existing datasets.

## Experimental swing checkpoint 3
- Separate developing extreme from prior-candle reversal reference; add wick and close candidates, independent full-history diagnostic and swing_audit CLI, 14 new isolated tests. Preserve v2 and raw hierarchy. Visual report v3. No algorithm acceptance, existing engine/dataset changes or new dependencies.

## Experimental swing checkpoint 4
- Add read-only swing_review CLI, exact PW/PC overlap, 1M outside-bar evidence and 12 isolated tests. Document proposed continuous Internal/Swing architecture. No detector, reference, UI or dataset change.

## Experimental swing checkpoint 5
- Add separate minute-informed PW candidate for fully separated active outside-bar crossings, sequential read-only audit, 12 isolated tests and optional visual report flag. Independent full-history integrity verified; target integration and visual acceptance pending. No changes to original PW/PC, data or V12.1.3.

## Experimental Internal Structure checkpoint 6
- Add shared-rule PW/minute-PW Internal Structure candidate, exact break and level provenance, separate structural audit and replay study; 12 new isolated tests and independent reconstructed-history audit pass. Target integration and semantic acceptance pending; reference engine and datasets unchanged.

## Experimental Internal Structure checkpoint 7
- Add opt-in responsive internal pivot-break candidate, independent reference/bias audit and visual study option. Preserve v1 as rejected comparison. 9 new isolated tests, 45 isolated tests total; full reconstructed-history audit passes. No protected-level promotion in v2, external qualification deferred.

## Experimental Swing Structure checkpoint 8
- Change research development order to external-first following user visual rejection of Internal v2 despite passing tests. Add independent Swing Structure candidate, external-only study and audit, 8 isolated tests. No data, previous detector or reference changes. Full target validation pending.

## Experimental Swing Structure checkpoint 9
- Integrate both external v1 candidates into main workspace with separate cached full-history indices, 15M/4H overlays, active levels, optional raw swings, causal replay and inspector provenance. Retain standalone reports and V12.1.3. Six projection tests passed; target API/frontend verification pending.

## Experimental Swing hierarchy checkpoint 10
- Add six selection-only rank hierarchy modes with independently preserved rank evidence, causally ordered alternating selected turns, website overlays and summary audit. Nine isolated core tests passed; targeted 2026 scan compares geometric/PW. No changes to prior break engines, datasets or dependencies. Target integration and semantic acceptance pending.

## Hierarchy external checkpoint 11
- Repair missing geometric hierarchy tail via actual ordered unranked intervening extrema; fix gap fixture timestamps. Add six hierarchy external structure selectors and candidate close-confirmed BOS/CHoCH and Strong/Weak lifecycle. Targeted diagnostic and 14 isolated core tests passed; configured full validation pending.

## Experimental checkpoint 12
- Add concurrent nested structural cycles, exact impulse Weak qualification and separate internal/outer chart overlays. Experimental; no acceptance or reference changes.

## Checkpoint 13 experiment
- Add adaptive PW leg selection-only profiles, exact causal evidence, replay and diagnostics. Existing engines preserved.

## Checkpoint 14 experiment
- Add adaptive SMC active progression comparison with close-confirmed BOS/CHoCH, explicit reference/protection basis and retained context; preserve selection-only profiles.

## Checkpoint 15 experiment
- Add Adaptive SMC V2 lifecycle with explicit initial/reset, transition, confirmed and reference-only breaks; original paths and V1 unchanged.

## Checkpoint 16
- Add range-owned Swing + Internal PW/MIPW; simplify normal selector to retained baselines and new candidates. Archive older experiments in code/API, not deleted. V12.1.3 remains standalone.
