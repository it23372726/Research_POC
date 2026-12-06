# Stage 1A.6 historical query service

> **Status update (2026-12-07):** Real-data query smoke and exact availability boundary passed on target. Configured inspection uses V2 and separate retrospective quality metadata. Current frontend uses coherent replay frames; read-only candle semantics unchanged. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

HistoryStore is a local, read-only Python service, not an HTTP API. It explicitly selects a canonical fingerprint and, for higher timeframes, a derived fingerprint. No implicit newest version. It validates identity hashes, schema and ordered partition bounds; the derived manifest must identify the selected parent and cutoff. It validates selected file sizes and SHA-256 hashes before reading, using the trusted local publication manifests.

## Query semantics
- All timestamps are UTC epoch milliseconds.
- Requested open-time range is [start_ms, end_ms).
- as_of_ms is mandatory and capped at the dataset coverage boundary.
- Only candles with available_at_ms <= effective as_of_ms are eligible. Derived candles must also be closed. Default excludes incomplete candles; include_incomplete=True includes closed incomplete candles for inspection only.
- No open higher-timeframe bars are reconstructed yet. Do not use stored full-interval OHLC as partial replay data.
- Page size: 1 to 5000, default 1500. Backward starts at newest eligible candle; forward starts at oldest. Response rows always ascending. Use next_cursor_ms as an exclusive open-time boundary for the next page, holding dataset, interval, range, cutoff and filter options fixed. No offset pagination.
- Canonical 1m rows are normalized to the same named fields as derived candles; prices remain scaled integers.
- Missing intervals are not fabricated. Query results are not a market-engine gap-recovery policy or a chronological multi-timeframe coordinator.

## Performance and integrity
Manifest bounds prune unrelated partitions. Scan eligible partitions in requested direction, filter and limit using lazy Polars scans, and stop after finding one extra eligible row. Responses are bounded; a query with few matching rows may inspect many partitions. Selected file hashes require reading bytes, and a single scan can process a monthly partition internally. No full-dataset materialization or unbounded in-memory cache. No latency benchmark yet. Physical checksums are stored separately from logical identity; this reader trusts the published local manifest and does not recompute every partition's logical row hash on each query. Full logical verification remains the responsibility of build/acceptance checks; concurrent mutation of dataset files is unsupported.

## CLI example
From backend/. Set DATASET_ROOT, CANONICAL_FINGERPRINT and DERIVED_FINGERPRINT in the current terminal session before running this command; shell exports do not persist across new sessions.

```sh
PYTHONPATH=src uv run --locked python -m research_poc.storage.history \
  --dataset-root "$DATASET_ROOT" \
  --canonical-fingerprint "$CANONICAL_FINGERPRINT" \
  --derived-fingerprint "$DERIVED_FINGERPRINT" \
  --interval 15m --start-ms 1714521600000 --end-ms 1714608000000 \
  --as-of-ms 1714522500000 --limit 10
```

At 2024-05-01 00:15 UTC, exactly the 00:00 15m candle is eligible in the requested range. One millisecond earlier, none is eligible. Canonical 1m queries may omit the derived fingerprint. Use --direction forward or backward and --cursor-ms for paging.

## Validation
Target Mac aggregation evidence: 45 tests passed; all derived counts and repeated fingerprint matched. New query tests: 11 passed in isolated Linux Python 3.13.5; actual Polars predicate and limit test skipped because Polars unavailable. Target Mac passed all 57 tests (including real Polars). Real-data query smoke check pending: the initial attempt stopped at a missing DATASET_ROOT environment variable. No new runtime dependency or dataset rebuild needed.

## Versioned inspection
HistoryStore accepts both v1 and v2 derived manifests and exposes the selected aggregation version. The optional configured inspection wrapper verifies checkpoint evidence and returns retrospective quality annotations separately. See [consolidated checkpoint](STAGE1A_CHECKPOINT.md).
