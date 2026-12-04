# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository, architecture and data policy, runtime pins, bootstrap tests.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [x] 1A.3 Historical source readers, checksums, inventory, gap audit and provenance records.
- [ ] 1A.4 Parquet storage, manifest and fingerprint.
- [ ] 1A.5 UTC timeframe aggregation.
- [ ] 1A.6 Historical query service.
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
Stage 1A.2: 12 unittest cases passed on target macOS, as reported by the user.
Stage 1A.3: 23 unittest cases passed in isolated Linux Python 3.13.5. Full read-only audit of uploaded copies returned exit 0: 196 sources, 3,714,122 observed of 3,714,123 expected candles, 712 zero-base-volume rows, only the known 2019-09-08 19:00 UTC gap. Formats: 115 API JSON, 57 headered CSV, 24 headerless CSV. All input checksums matched. Source checksums are checked against supplied sidecars, not re-fetched from Binance. Target macOS verification for the new increment pending.

No Parquet output, dependency lock, official higher-timeframe comparison or market engine yet.

## Next
Verify 23 tests and full source audit on target macOS. Implement partitioned Parquet, canonical manifest, logical fingerprint, transactional publication and reproducibility tests. Keep development on feature/data-pipeline until acceptance.
