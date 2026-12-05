# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository and runtime pins.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source ingestion and coverage audit (target Mac verified).
- [x] 1A.4 Canonical Parquet storage, manifest and fingerprint (target Mac verified).
- [x] 1A.5 UTC timeframe aggregation (target Mac build and repeat verified).
- [ ] 1A.6 Historical query service (implemented; target Mac 57 tests passed; real-data integration smoke check pending).
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
Target Mac: 45 tests passed without skips. Canonical build: 3,714,122 rows, 85 partitions, one known gap (2019-09-08 19:00 UTC), 712 zero-volume candles. Canonical fingerprint: 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265. Derived build: all eight timeframes matched expected counts, each accounted for all parent rows; 85 partitions per timeframe. Derived fingerprint: 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab. Both builds reproduced their fingerprints and verified existing outputs on repeat. Reported combined processed size 205M. Evidence supplied by user terminal output, not a remote execution on the Mac.

Stage 1A.6: 12 new isolated Linux Python 3.13.5 tests executed, 11 passed, 1 skipped (Polars unavailable). Synthetic partition reader tests cover paging, cutoff, incomplete flags, selected-file corruption, manifest identity, and input validation. User-reported target macOS run: all 57 tests passed without skips, including actual Polars query test. Real-data smoke check stopped before store construction because DATASET_ROOT was absent from the current shell environment; rerun after exporting dataset root and both fingerprints. Git blob hashes of both new Python files matched tested files.

## Next
Rerun the historical query smoke check with all three environment variables defined. The exact user-generated backend/uv.lock is committed; reviewed against pyproject.toml, with public PyPI sources and pinned Polars/runtime 1.35.2. Uploaded lock SHA-256: 57d6f8ff65789f2b476a32604644a30332ba83279f0913db4d02ed783086e1a3. Perform official Binance higher-timeframe comparisons, independent integrity review and full pipeline acceptance. No market engine, chart, strategies or ML yet.
