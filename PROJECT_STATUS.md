# Project status

Stage 0 complete. Stage 1A authorized. Public repository, native macOS ARM64 target.

## Stage 1A
- [x] 1A.1 Repository and runtime pins.
- [x] 1A.2 Exact canonical candle contract.
- [x] 1A.3 Source ingestion and coverage audit (target Mac verified).
- [x] 1A.4 Canonical Parquet, manifest and fingerprint (target Mac verified).
- [ ] 1A.5 Versioned UTC aggregation (v1 Mac verified; v2 full raw logical run verified, target Parquet pending).
- [x] 1A.6 Bounded historical query service (v1 target Mac verified; v2 and configured inspection pending target).
- [ ] 1A.7 Full validation (v2 geometry passes independently; unresolved archive/API source disagreements).
- [ ] 1A.8 Final acceptance checkpoint (pending source review and target batch).

## Evidence

Target Mac: 78 tests passed and direct source cross-check completed at f2905bf. Canonical baseline 3,714,122 observed rows, 85 partitions, one missing minute 2019-09-08 19:00 UTC, 712 zero-trade minutes. Canonical fingerprint 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265. V1 derived fingerprint 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab. Earlier 765/765 partition integrity checks; query smoke tests passed for all nine intervals and 15m availability boundary. Warm median 1.976–4.639 ms, worst 6.344 ms; 4h pages contained 198 rows.

Direct cross-check report SHA-256 1966951278191b93112bd928c9609b550fcdd92fa83e70e18dc48130db49857f: local and REST 1m match all 240 minutes of the 2019 launch window and all 60 minutes of the August 2025 window; 46/240 differences in November 2023, 75/240 in October 2024; latter also has inconsistent official higher-timeframe responses. Three current published archive checksums match local archives. Do not silently treat the direct REST response as authoritative or replace canonical source data.

## Batched v2 implementation

V2 active-trade price geometry with all-inactive observed-price fallback, keeping all source rows, activity sums, completeness and nominal boundaries. V1 remains explicitly selectable. Independent Linux raw-file computation using byte-identical committed aggregation and Candle1m modules verified all 196 accompanying source hashes, reproduced v1 fingerprint exactly, and computed v2 logical fingerprint 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511. All eight timeframe counts and constituent accounting unchanged; 70 OHLC changes and one provenance-only change, 169 entirely inactive buckets. V2 matches all original 42 official reference hashes and all 41 additional consistent-window reference candles (one overlap between sets). Seven new trade-geometry tests passed in isolated Python 3.13.5 using the exact aggregation and domain modules and extracted independent reducer. Actual Polars serialization and remaining 12 new test cases pending target Mac; total expected 97 tests. No canonical source changes.

A single checkpoint command now builds and repeats v2, checks the independent fingerprint, verifies partitions and both reference sets, benchmarks queries, checks all contiguous zero-trade runs against direct REST and rechecks disputed complete 4h windows at 1m/15m/4h resolutions. Separate source-quality evidence and persistent local inspection configuration are written outside Git. Known disputed windows remain explicitly unresolved, even if later minute requests agree. Configured inspection returns retrospective quality annotations separately from candle data; not a research acceptance gate or engine input.

## Next

Run the 97-test suite and consolidated checkpoint from backend/ as described in docs/STAGE1A_CHECKPOINT.md. Review the one resulting local report and choose a defensible source-revision or quarantine policy; no automatic correction. Source discrepancies block final research-grade acceptance, but do not require rebuilding the canonical baseline to inspect the data. No chart, market engine, strategy or ML implementation yet.
