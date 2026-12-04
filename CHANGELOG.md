# Changelog

## Unreleased (Stage 1A.3)
- Added strict source inventory for the agreed BTCUSDT history, including the first partial UTC day.
- Added read-only verified ZIP/CSV and recovered JSON adapters, with separate checksum authorities.
- Added chronological coverage audit, per-source provenance, zero-volume count and explicit gap reporting.
- Added 11 synthetic source tests; all 23 cumulative tests passed in the isolated test environment.
- Full uploaded dataset audit reproduced the established baseline.

## Unreleased (Stage 1A.2)
- Audited actual source decimal precision and adopted exact scaled integer units.
- Added immutable canonical one-minute candle contract and strict decimal conversion.
- Added 10 synthetic domain tests.

## 0.1.0 (bootstrap)
- Initialized public repository, documented approved architecture and data policies.
- Pinned target Python 3.12.16 and Node 24.23.0.
- Added dependency-free backend package stub and bootstrap tests.
