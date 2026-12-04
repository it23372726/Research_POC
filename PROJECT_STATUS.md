# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository and runtime pins.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source ingestion and coverage audit (target Mac verified).
- [x] 1A.4 Canonical Parquet storage, manifest and fingerprint (target Mac verified).
- [ ] 1A.5 UTC timeframe aggregation (implemented; target Mac build and tests pending).
- [ ] 1A.6 Historical query service.
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
Target Mac: 30 tests passed without skips, including real Polars 1.35.2 round-trip. Both full canonical builds returned 3,714,122 rows, 85 partitions, one missing minute, identical fingerprint 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265, second build reused=true. Reported processed size 137M. The preceding source audit confirmed the known 2019-09-08 19:00 UTC gap only and 712 zero-volume candles. User generated uv.lock locally; it has not yet been received or committed.

Stage 1A.5: isolated Linux Python 3.13.5 ran 15 new tests (14 passed, 1 skipped because Polars unavailable); the four storage tests used a synthetic codec. Exact prior domain/Parquet helper files reproduced; unrelated raw audit import stubbed. No full derived build or exchange comparison yet.

## Next
Commit the actual reviewed uv.lock, run the full 45-test suite on the target Mac, generate derived datasets twice, verify expected counts and stable fingerprint. Then add bounded historical query service. No market engine, strategies or ML yet.
