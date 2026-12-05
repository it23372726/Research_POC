# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository and runtime pins.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source ingestion and coverage audit (target Mac verified).
- [x] 1A.4 Canonical Parquet storage, manifest and fingerprint (target Mac verified).
- [x] 1A.5 UTC timeframe aggregation (target Mac build and repeat verified).
- [x] 1A.6 Historical query service (target Mac unit tests and real-data integration verified).
- [ ] 1A.7 Full validation (65 tests and all partitions passed; one official OHLC discrepancy under investigation).
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
Target Mac: 45 tests passed without skips. Canonical build: 3,714,122 rows, 85 partitions, one known gap (2019-09-08 19:00 UTC), 712 zero-volume candles. Canonical fingerprint: 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265. Derived build: all eight timeframes matched expected counts, each accounted for all parent rows; 85 partitions per timeframe. Derived fingerprint: 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab. Both builds reproduced their fingerprints and verified existing outputs on repeat. Reported combined processed size 205M. Evidence supplied by user terminal output, not a remote execution on the Mac.

Stage 1A.6: 12 new isolated Linux Python 3.13.5 tests executed, 11 passed, 1 skipped (Polars unavailable). Synthetic partition reader tests cover paging, cutoff, incomplete flags, selected-file corruption, manifest identity, and input validation. User-reported target macOS run: all 57 tests passed without skips, including actual Polars query test. Real-data smoke check stopped before store construction because DATASET_ROOT was absent from the current shell environment; rerun after exporting dataset root and both fingerprints. Git blob hashes of both new Python files matched tested files.

## Stage 1A.6 target Mac integration evidence
User-reported smoke test: all nine timeframe query counts matched and 15m cutoff test returned 0 rows before closure and 1 at closure. First 1m query 150.63 ms, subsequent nonempty queries 1.02–4.47 ms; these are individual small-query measurements, not controlled benchmarks. Lock-file pull blocked by an untracked local copy; resolve by comparing blob hashes, backing up the local copy, and fast-forwarding.

## Stage 1A.7 implementation evidence
Retrieved 42 official Binance USD-M futures trade-price klines in 14 requests, covering eight derived intervals and additional 15m/4h windows in Sep 2019, Jan 2020 and Sep 2026. Stored only exact-unit reference hashes and request metadata. Eight new synthetic validation tests passed in the isolated environment; source and test Git blob hashes match the tested files. Full partition verification, official comparison and repeated benchmarks must run on target Mac. Reference samples are not proof of correctness for every candle. No claim of matching Binance yet.

## Stage 1A.7 target Mac results
User-reported 65/65 tests passed; lock-file conflict resolved and locked sync succeeded. 85 canonical and 680 derived partitions verified. 42/42 samples present, complete, activity and constituent agreement; 41/42 official OHLC agreement. The discrepant 4h sample is 2019-09-09 00:00 UTC. Fresh exchange queries reproduce the difference: 171 leading zero-trade minutes carry an old price, and active-only geometry matches the official 4h. See docs/ZERO_TRADE_REVIEW.md. Warm benchmark median range 1.976–4.639 ms, max 6.344 ms, 10 repetitions per case; 4h requests returned 198 rows rather than 1500.

## Next
Target Mac passed all 70 tests. Zero-trade diagnostic confirms 712 inactive minutes and 70 price-changing buckets across timeframes. Additional connector reference results conflict internally for the October 2024 window. Run the direct source cross-check described in docs/ZERO_TRADE_FOLLOWUP.md before deciding a versioned aggregation policy. Do not change raw data or overwrite existing versions. Persistent local configuration and acceptance checkpoint remain pending. No engine, chart, strategies or ML yet.

## Cross-check correction
Initial direct diagnostic failed with a timestamp-bound exception. Identified an unaligned August 2025 30m request; fixed shared UTC window alignment and added contextual errors and eight regression tests. Target execution pending. Stage 1A.7 remains open.
