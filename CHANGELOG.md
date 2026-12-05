# Changelog

## Unreleased (Stage 1A.7 discrepancy review)
- Recorded Mac results: 65 tests, all 765 partition checks, 41/42 OHLC matches and 42/42 activity and constituent matches.
- Independently reproduced a zero-trade carry-price discrepancy in the early 2019 4h history.
- Added read-only full-history zero-trade diagnostic and five passing isolated unit tests. Target integration pending. No aggregation policy change.

## Unreleased (Stage 1A.7)
- Added 42 Binance higher-timeframe reference fingerprints covering all eight derived intervals.
- Added offline sample comparison, independent minute reducer, full published partition verification and warm query benchmarks.
- Added eight synthetic verification tests, passed in isolation; real-data validation pending.
- Recorded successful Mac historical query smoke check.

## Unreleased (Stage 1A.6)
- Added manifest-bound historical query service with explicit dataset fingerprints and as-of cutoff.
- Added partition pruning, forward/backward keyset pagination, page limits and closed/complete filtering.
- Added 12 new query tests: 11 passed with synthetic fixtures, actual Polars query test skipped in isolated Linux.
- Recorded successful target Mac aggregation builds and stable derived fingerprint.
- Target Mac subsequently passed all 57 unit tests; real-data query smoke check pending shell configuration.
- Committed the exact user-generated Python dependency lock after review.

## Unreleased (Stage 1A.5)
- Added single-pass deterministic UTC aggregation for eight derived timeframes.
- Preserved exact wick-source minute timestamps, observed counts and closed/complete flags.
- Added versioned monthly derived Parquet publication, verified parent identity and reuse.
- Added 15 new tests: 14 passed in isolation, real Parquet test skipped; target Mac subsequently verified all 45 tests and both derived builds.

## Unreleased (Stage 1A.4)
- Added monthly canonical Parquet builder and exact Int64 schema.
- Added logical row digests, provenance-bound dataset fingerprint and physical partition hashes.
- Added staged publication and verified reuse; no gap filling.
- Pinned Polars 1.35.2. Target Mac verified all 30 tests, full 85-partition build and identical fingerprint on reuse. uv.lock subsequently reviewed and committed.

## Unreleased (Stage 1A.3)
- Added strict source inventory, verified CSV and JSON adapters, gap audit and provenance.
- Target Mac verified 23 tests and full baseline coverage.

## Unreleased (Stage 1A.2)
- Added exact scaled integer candle contract, precision audit and 10 domain tests.

## 0.1.0 (bootstrap)
- Initialized repository, architecture, policies and runtime pins.
