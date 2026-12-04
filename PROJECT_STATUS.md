# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository, architecture and data policy, runtime pins, bootstrap tests.
- [x] 1A.2 Canonical 1m candle contract and precision audit.
- [ ] 1A.3 Source adapters and checksum verification.
- [ ] 1A.4 Parquet storage, manifest and fingerprint.
- [ ] 1A.5 UTC timeframe aggregation.
- [ ] 1A.6 Historical query service.
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Evidence
12 stdlib unittest cases passed in an isolated Linux Python 3.13.5 environment (2 bootstrap, 10 domain). Target macOS Python 3.12.16 verification pending. Precision audit verified accompanying SHA-256 files and inspected 3,714,122 source rows, not a full new pipeline run. Dependency lock and frontend app are not yet present. No market-structure engine or Mac-local checkout has been performed.

## Next
Implement source discovery, strict ZIP/CSV and API JSON adapters, source validation and provenance tests on feature/data-pipeline. Do not merge this branch as a completed Stage 1A foundation until acceptance checks pass.
