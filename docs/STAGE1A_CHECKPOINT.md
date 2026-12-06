# Consolidated Stage 1A checkpoint

> **Status update (2026-12-07):** The Target result section below is authoritative for the executed data checkpoint. Geometry and reproducibility passed, but source review remains pending; later UI/engine verification does not waive this gate. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

## Versioned geometry

Version 1 is the original all-observed-minute OHLC. Version 2 (default) uses only minutes with trade_count > 0 for OHLC and wick provenance if a bucket has any trades. Otherwise it uses observed geometry; that fallback is a carried price, not evidence of a trade. Earliest eligible minute wins equal wick ties. All observed minute slots, including zero-trade ones, count toward completeness; all activity sums remain exact and unchanged. Source rows and nominal interval boundaries remain immutable. No fabricated empty intervals. The stored derived column schema is unchanged. The aggregation version is part of the logical identity. Reproduce old v1 with the derived CLI flag --aggregation-version 1. The history reader validates and reports the selected version.

The direct report confirms v2 matches 41 official candles in source-consistent windows (September 2019 and August 2025); original 42 reference hashes also match v2 on the independent full raw-data run. Reference sets overlap at the September 9, 2019 4h candle. This is evidence for the rule, not proof of universal exchange behavior. In the independent Linux full raw computation, v1 fingerprint exactly reproduced 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab; v2 fingerprint is 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511. All 196 supplied source checksums matched; all 3,714,122 candles processed. 70 OHLC changes and one provenance-only change, no changes to activity/completeness or counts. No real Parquet serialization was available in the isolated environment. Seven new trade-geometry tests passed with byte-identical domain and aggregation code and the extracted independent reducer. Remaining 12 new tests and the full 97-test suite require target execution.

## Source-quality review

The published monthly archive bytes match the current checksums for 2023-11, 2024-10 and 2025-08. Direct cross-checks show real disagreements in 2023-11 and 2024-10 windows, including mutually inconsistent October higher-timeframe references. These are source discrepancies, not automatically established exchange corrections. The baseline has 712 observed zero-trade minutes in 52 contiguous runs (full raw scan). The checkpoint queries each run plus one surrounding minute on either side, records differences and request failures, then rechecks each disputed complete 4h window with direct 1m, 15m and 4h requests. Candidate classifications indicate which minute reconstruction agrees with both official resolutions, not which source is authoritative. Known broad disputed windows remain explicitly flagged, irrespective of new minute responses. This targeted review is not external verification of every historical minute. No raw/processed baseline data are replaced. No automatic repairs. An unresolved source disagreement blocks unconditional research-grade acceptance.

## Single target-machine run

From backend/:

```sh
git -C .. fetch origin
git -C .. merge --ff-only origin/feature/data-pipeline
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.market_data.checkpoint \
  --dataset-root "$DATASET_ROOT" \
  --canonical-fingerprint "$CANONICAL_FINGERPRINT"
```

The checkpoint builds v2 twice and verifies reuse, compares expected logical identity, verifies all 765 published partitions, runs original and additional reference checks, warm query benchmarks, and bounded direct REST diagnostics. It reports progress on stderr. No dependency changes. It does not modify existing v1 or canonical data. Network is needed for the source-quality review; --skip-network is available only for offline geometry checks, not acceptance. Requests use system curl with TLS verification. Errors are retained as unverified scopes. If all geometry checks pass but sources are unresolved, the expected exit status is 2 with status pending_source_review. Geometry failure likewise exits 2 with status blocked_geometry_validation. A hard build/integrity exception stops without claiming successful validation.

The latest report is at DATASET_ROOT/stage1a_checkpoint.json. An immutable-by-convention fingerprinted evidence copy under DATASET_ROOT/reports/stage1a/ is used for persistent local configuration. Do not upload raw or generated market data to Git. The report can be provided privately for analysis. Report identity includes timing measurements and local paths; it is not the dataset fingerprint.

## Local inspection configuration

Only if geometry passes, checkpoint writes repository config/dataset.local.json (ignored by Git) with dataset root, explicit canonical/derived identities, status and report/quality fingerprints. A failed subsequent geometry check does not change this configuration or its selected evidence. Future checkpoint calls may omit dataset root and canonical fingerprint and use the configuration.

For chart inspection, use research_poc.storage.configured.InspectionHistory or CLI:

```sh
PYTHONPATH=src uv run --locked python -m research_poc.storage.configured \
  --interval 15m --start-ms 1714521600000 --end-ms 1714608000000 \
  --as-of-ms 1714522500000 --limit 10
```

This service verifies the configured evidence and dataset identities. It returns the same causal candle page plus separate inspection metadata with source_disagreement, unverified_source_window or not_flagged and has_trades. not_flagged does not mean independently verified. Annotations are retrospective source-quality metadata, not historical trading features. Disputed candles are visible for inspection; none are silently removed. The ordinary history service remains usable for explicit version selection. Future research runs require a separately approved source-quality and gap policy. This is not a completed chart or market engine.

## Target result
The Mac run at 1cff88b passed all 97 tests, matched the independent V2 fingerprint and both reference sets, and verified all 765 partitions. Local configuration was written. Source review found five differing runs (197 disputed minutes), 47 identical, zero failed. The checkpoint is approved for chart inspection only, with status pending_source_review. The report is retained locally. No changes to raw or canonical sources, and no research-grade approval.
