# Changelog

## Unreleased (Stage 1A.4)
- Added monthly canonical Parquet builder and exact Int64 schema.
- Added logical row digests, provenance-bound dataset fingerprint and physical partition hashes.
- Added staged publication and verified reuse; no gap filling.
- Added six storage-independent tests and one real Parquet test. 29 cumulative tests passed and one skipped in isolated Linux; actual Parquet run and uv.lock pending target verification.
- Pinned Polars 1.35.2.

## Unreleased (Stage 1A.3)
- Added strict source inventory, verified CSV and JSON adapters, gap audit and provenance.
- Target Mac verified 23 tests and full baseline coverage.

## Unreleased (Stage 1A.2)
- Added exact scaled integer candle contract, precision audit and 10 domain tests.

## 0.1.0 (bootstrap)
- Initialized repository, architecture, policies and runtime pins.
