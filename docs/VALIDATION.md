# Stage 1A.7 — local validation

> **Status update (2026-12-07):** Initial V1 price mismatch motivated the trade-aware V2 review. V2 passed all 42 original and 41 additional direct-group samples on target, with overlapping samples; targeted source discrepancies remain. See STAGE1A_CHECKPOINT.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

The verifier is read-only and uses the committed reference hashes, so no network access or extra dependencies are required at validation time.

## Reference provenance and scope

Retrieved using Binance USD-M futures trade-price klines (BTCUSDT, /fapi/v1/klines). 14 requests of three rows each, for 42 reference candles. All eight intervals are sampled in May 2024; 15m and 4h also sampled on 2019-09-09, 2020-01-01 and 2026-09-29. Weekly starts Monday 2024-05-06. Request time bounds and counts are in backend/tests/fixtures/binance_reference_hashes.json. End bound is exclusive in the fixture; API endTime used end_ms - 1.

Exact normalization uses price x100, base x1000, quote x100000, integer trade counts. SHA-256 over comma-separated ASCII integer values, prices in OHLC order and activity in base, quote, count, taker-base, taker-quote order. Only digests are committed, not the raw reference market rows. These reference hashes were generated from retrieved official rows, not the local canonical dataset. Hash comparisons do not identify the precise field of an exchange-only mismatch; fetch the reference request again for diagnosis. No tolerances or automatic reconciliation.

## Procedure

1. Check all 65 tests on the locked environment.
2. Verify full canonical and derived logical and physical partition hashes with existing verification functions.
3. Compare official reference price/activity hashes against stored derived rows; independently reduce constituent 1m rows for the same samples, including wick provenance and completeness.
4. Benchmark repeated 1500-row requests (or fewer if unavailable), warm-up excluded, forward and backward for 1m, 15m, 4h over April 1 to May 4 2024 UTC. Report median/max and partitions read. These are warm local measurements, not a latency guarantee.

From backend/ with all three environment variables set:

```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.market_data.validation \
  --dataset-root "$DATASET_ROOT" \
  --canonical-fingerprint "$CANONICAL_FINGERPRINT" \
  --derived-fingerprint "$DERIVED_FINGERPRINT"
```

Expected integrity counts: 85 canonical and 680 derived partitions. Expected sample count: 42. A mismatch produces a report and nonzero exit; investigate rather than alter source candles. Report output can be saved outside Git. The independent reducer is sample-based; full partition verification checks internal integrity, not independent exchange correctness for all rows. No partial higher-timeframe reconstruction or engine is implemented here.

## Evidence

Eight new synthetic tests passed in isolation. They test exact hash encoding, independent reduction, wick ties, duplicate rejection, minute pagination, matching/missing/mismatched samples and malformed fixture detection. Real Polars CLI validation and exchange agreement remain unverified until the target Mac run. Stage 1A.6 real-data smoke test passed on target Mac per user-provided terminal output.
