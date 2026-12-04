# Project status

Stage 0 complete; Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A milestones
- [x] 1A.1 Initial repository, architecture and data policy, runtime pins, bootstrap tests authored.
- [ ] 1A.2 Canonical data contracts and precision audit.
- [ ] 1A.3 Source parsing and checksum verification.
- [ ] 1A.4 Parquet storage, manifest and fingerprint.
- [ ] 1A.5 UTC timeframe aggregation.
- [ ] 1A.6 Historical query service.
- [ ] 1A.7 Automated tests, full ingestion and official candle comparisons.
- [ ] 1A.8 Acceptance checkpoint.

## Validation status
Bootstrap test execution pending. No dependency lock or frontend app yet. Prior dataset audit must be reproduced by the new pipeline. No engine implementation or Mac-local checkout has been performed.

## Next
Run bootstrap tests, then implement exact canonical candle contracts on a feature branch. Do not merge unverified work as a stable data foundation.
