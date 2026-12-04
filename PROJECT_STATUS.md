# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository and runtime pins.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source ingestion and coverage audit (target Mac verified).
- [x] 1A.4 Canonical Parquet storage, manifest and fingerprint (target Mac verified).
- [x] 1A.5 UTC timeframe aggregation (target Mac build and repeat verified).
- [ ] 1A.6 Historical query service (implemented; target Mac tests and integration smoke check pending).
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
Target Mac: 45 tests passed without skips. Canonical build: 3,714,122 rows, 85 partitions, one known gap (2019-09-08 19:00 UTC), 712 zero-volume candles. Canonical fingerprint: 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265. Derived build: all eight timeframes matched expected counts, each accounted for all parent rows; 85 partitions per timeframe. Derived fingerprint: 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab. Both builds reproduced their fingerprints and verified existing outputs on repeat. Reported combined processed size 205M. Evidence supplied by user terminal output, not a remote execution on the Mac.

Stage 1A.6: 12 new isolated Linux Python 3.13.5 tests executed, 11 passed, 1 skipped (Polars unavailable). Synthetic partition reader tests cover paging, cutoff, incomplete flags, selected-file corruption, manifest identity, and input validation. Actual Polars query test, full target suite (57 tests) and historical query smoke checks pending. Git blob hashes of both new Python files matched tested files.

## Next
Verify queries and all 57 tests on target Mac. Review and commit the generated backend/uv.lock (not yet received). Perform official Binance higher-timeframe comparisons, independent integrity review and full pipeline acceptance. No market engine, chart, strategies or ML yet.
