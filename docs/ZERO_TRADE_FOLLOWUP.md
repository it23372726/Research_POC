# Zero-trade follow-up (Stage 1A.7)

> **Status update (2026-12-07):** Direct cross-check script succeeded on target; later consolidated quality checkpoint checked all 52 inactive runs, finding 197 disputed minutes across five runs. No automatic corrections. See STAGE1A_CHECKPOINT.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

Target Mac: 70 tests passed; uploaded zero_trade_audit.json was inspected. 712 zero-trade and zero-base-volume minutes, no disagreements, all flat OHLC. Last inactive minute 2025-08-29 06:36 UTC. Across the eight derived timeframes, 425 affected buckets, 70 mixed buckets change OHLC with active-only geometry, one additional mixed bucket changes only wick provenance, 169 fully inactive buckets. By interval (affected / price changes / provenance-only / entirely inactive): 5m 173/19/1/121, 15m 76/15/0/31, 30m 52/11/0/12, 1h 37/7/0/4, 2h 30/7/0/1, 4h 26/6/0/0, 1d 17/4/0/0, 1w 14/1/0/0.

Additional Binance connector samples agree with active-only geometry at several dates and across 5m, 15m, 30m, 2h, 4h, 1d and 1w. However returned data for 2024-10-28 20:00 UTC is internally inconsistent: the returned first 1h trade count 77957 exceeds the enclosing 2h count 61306, and the returned 120 1m rows have no zero-trade minutes, whereas the pinned archive-based diagnostic reports 74 zero-trade minutes in the same 2h window. This could reflect inconsistent reference retrieval or a source revision; it does not establish which source is correct. Do not interpret these connector results as reliable exchange ground truth for the affected window. No aggregation policy or canonical dataset has changed.

The official public-data documentation says that USD-M klines originate from /fapi/v1/klines and archives may be revised: https://github.com/binance/binance-public-data#updates. Previously verified accompanying checksums do not establish that the current published archive is identical.

## Target-machine cross-check

A read-only diagnostic uses macOS system curl (normal TLS validation) to fetch bounded direct REST responses and current official archive checksums, comparing them against the pinned local 1m data. It reports per-window row differences, zero-trade counts, each official higher-timeframe candle, both observed and active-only geometry, and activity comparisons. It does not automatically repair data, or infer prices for fully inactive intervals. Report contains exact scaled integer units; save outside Git.

From backend/ with the three dataset environment variables exported:

```sh
PYTHONPATH=src uv run --locked python -m research_poc.market_data.source_crosscheck \
  --dataset-root "$DATASET_ROOT" \
  --canonical-fingerprint "$CANONICAL_FINGERPRINT" \
  --derived-fingerprint "$DERIVED_FINGERPRINT" \
  > "$DATASET_ROOT/source_crosscheck.json"
```

Direct network execution and new diagnostic tests are pending; no claim of successful execution. If curl fails, retain the error, do not disable TLS. Use the report to determine whether a versioned trade-aware policy can be validated or whether source data need separate revision tracking. Stage 1A acceptance remains open.

## Diagnostic correction
Initial target execution stopped on unexpected Binance response time bounds. Review identified an unaligned 30m request in the August 2025 case (06:15–06:45 UTC). The actual failing request was not recorded by the original exception. The revised code expands each case to the common UTC interval grid (August case: 06:00–07:00 UTC), retains the original requested bounds in the report, rejects unaligned requests before networking and includes interval and timestamps in response errors. Missing rows remain missing; invalid timestamps are not silently accepted. Eight mocked regression tests added, execution pending. Rerun the 78-test suite and direct cross-check. No dataset or aggregation policy change.
