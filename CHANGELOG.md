# Changelog

## Unreleased (Stage 1A.5)
- Added single-pass deterministic UTC aggregation for eight derived timeframes.
- Preserved exact wick-source minute timestamps, observed counts and closed/complete flags.
- Added versioned monthly derived Parquet publication, verified parent identity and reuse.
- Added 15 new tests: 14 passed in isolation, real Parquet test skipped; target build pending.

## Unreleased (Stage 1A.4)
- Added monthly canonical Parquet builder and exact Int64 schema.
- Added logical row digests, provenance-bound dataset fingerprint and physical partition hashes.
- Added staged publication and verified reuse; no gap filling.
- Pinned Polars 1.35.2. Target Mac verified all 30 tests, full 85-partition build and identical fingerprint on reuse. uv.lock locally generated, awaiting commit.

## Unreleased (Stage 1A.3)
- Added strict source inventory, verified CSV and JSON adapters, gap audit and provenance.
- Target Mac verified 23 tests and full baseline coverage.

## Unreleased (Stage 1A.2)
- Added exact scaled integer candle contract, precision audit and 10 domain tests.

## 0.1.0 (bootstrap)
- Initialized repository, architecture, policies and runtime pins.
