# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository and runtime pins.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source ingestion and coverage audit (target Mac verified).
- [ ] 1A.4 Parquet storage, manifest and fingerprint (code committed; real Parquet and lock verification pending).
- [ ] 1A.5 UTC timeframe aggregation.
- [ ] 1A.6 Historical query service.
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
User-reported target Mac: 23 tests passed; full source audit matches 3,714,122 of 3,714,123 expected candles, 712 zero-volume rows, known 2019-09-08 19:00 UTC gap only; 115 API JSON, 57 headered CSV, 24 headerless CSV. Stage 1A.4 isolated Linux Python 3.13.5: 29 passed, 1 skipped (Polars unavailable; DNS prevented installation). Storage transaction tests use a test double; actual Parquet and full-build validation not yet executed.

## Next
Generate and retain backend/uv.lock on target Mac, run all 30 tests without skips, build and repeat canonical dataset; verify fingerprint, 85 partitions and 3,714,122 rows. Then implement UTC aggregation. No engine or trading logic yet.
