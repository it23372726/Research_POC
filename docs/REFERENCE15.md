# V12.1.3 internal reference-port candidate

> **Status update (2026-12-07):** The 15M-only full-history candidate has since been generated and verified internally; the combined Goal 1 candidate is also operational. Direct Pine parity remains unverified. See ANALYSED_DATASET.md and PRIMARY_GOAL1.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

This is the first actual SMC reference-port slice, not the verified full V12.1.3 engine. Source inspected: original private SMC_Research_Engine_v12_1_3.pine, 2700 lines, SHA-256 d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817. Original Pine not added to public Git. Separate technical specification was not located. Candidate code derived from the inspected source; Pine execution/parity not performed.

## Source mapping
- 556–653: clipped close-noise EWMA, Wilder ATR seed/update, clipped smoothed 4h volatility, sequential directional evidence, adaptive scales/buffers.
- 886–1098: adaptive close directional change, frozen reversal thresholds, wick geometry, earliest tied wick, safe post-extreme counter geometry and local DC reset.
- 1100–1566: internal parser (symmetric representation), bootstrap ratchets, pre-bar snapshots, priming invalidation, Weak target, BOS-promoted protection, provisional CHoCH, reclaim/Failed CHoCH reset, geometry committed after detection.
- 2456–2580: fixed-anchor chronological processing and post-warmup 15m-to-4h volatility accumulator. No external Goal 1 structural parser.
- 769–798: BOS solid, CHoCH dashed, Failed CHoCH dotted, bootstrap and priming events not drawn.

Prices and source wick minutes stay exact integer units, while scales and thresholds use float USDT. Pine uses the 15m source bar time, retained separately from the supplemental 1m wick source timestamp. Qualification and confirmation are available at completed 15m boundaries. The fixed engine start is 2024-05-01 00:00 UTC, not chart display start. Complete contiguous 15m inputs required in this candidate; a missing/incomplete slot fails closed. No final research gap policy. Uses V2 derived candles, not proven identical to TradingView's feed. Explicit tick_units input, baseline trial 10 cents (0.10 USDT), not a verified syminfo.mintick. Threshold arithmetic and platform comparison/rounding parity remain to be checked. Directional evidence is the standalone accumulator with internal reset events; external Goal 1 evidence resets are not implemented and evidence traces need not equal full Pine state.

## Independent test evidence
The 12 new parser tests and three trace/projection tests passed in isolated Python 3.13.5. Exact code/test Git blob hashes checked. Storage checkpoint/quality imports were stubbed in projection unit tests; actual publication is a target smoke check. Six frontend replay-model tests passed in Node 22.16.0 (five existing plus one new); exact replay source/test blob hashes checked. Full React build/browser not executed here.

Independent raw-data check: verified May 2024 monthly archive against accompanying SHA-256, parsed exact 1m rows, aggregated V2 15m and ran the byte-identical candidate. 2976 completed candles, 247 raw qualified pivots. 29 parser events: 7 Bootstrap Resolve, 12 BOS, 4 CHoCH, 3 Failed CHoCH, 3 Priming Reset. Every BOS origin predated trigger bar. Independent seven-day rerun equalled first 672 traces. Trace digest (sorted compact JSON, exact settings, full month): a2c6ba6b2553c763b90aa1516f7e569723761e9a314f0d0332f494f9fb092431. The Mac smoke test checks that identity using the frozen derived V2 dataset. This is Python raw-versus-Parquet reproducibility, not TradingView parity.

## Local artifact and chart
Separate fingerprinted report under external dataset reports/reference15, ignored config/reference15.local.json. Includes source/code fingerprints, dataset/quality identity, settings, trace hash, fixed initialization and explicit false parity/research flags. Candidate span bounded to May 2024. No engine execution on chart query. API exposes only as-of snapshot/events; candidate prices serialized as strings and include source minute, qualification, trigger, promoted Strong and provenance. Separate selector V12.1.3 15M candidate; diagnostic options remain distinct. 4h overlay disabled for this engine. Active weak and strong levels drawn from current state. Bootstrap/priming events remain in inspector only. Line x coordinates project to containing display bars; if confirmation boundary is not loaded, endpoint falls back to the last containing completed bar. This is an approximate chart rendering, exact times remain in inspector. No lifecycle history or full 4h state yet.

## Target verification
Branch engine/v12-reference based on verified chart c07f274. Run from repo root:
```sh
bash scripts/verify-reference-workspace.sh
bash scripts/dev.sh
```
Expected 128 backend tests, 25 frontend tests, independent trace and real API checks, build. Choose Reference start and V12.1.3 15M candidate. Jump into May 2024, inspect levels, use 15m replay and compare against Pine with same source/feed, parameters and history anchor. Confirm instrument tick separately before certifying parity. No raw data, lock or dependency changes.

## Remaining
Full reference traces against TradingView (event type, direction, price, source and confirmation, pre/post state); 4h Goal 1 parser including hybrid/CHoCH-only, external snapshots/pullback geometry, BOS/CHoCH/failed transitions and lifecycle. Do not interpret candidate as full SMC engine or authorize research dataset generation. Do not implement Goal 2, strategies or ML yet.
