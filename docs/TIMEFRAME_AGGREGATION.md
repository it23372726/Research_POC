# Stage 1A.5: deterministic timeframe aggregation

> **Status update (2026-12-07):** Both V1 and V2 immutable versions exist; V2 is the configured inspection default and matched the sampled reference sets on target. See STAGE1A_CHECKPOINT.md for trade-aware geometry, identities and unresolved source disagreements. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

**Version 1 reference documentation.** Version 2 is now the default, uses active-trade OHLC where trades exist, and retains all observed slots. See [consolidated checkpoint](STAGE1A_CHECKPOINT.md). The v1 command below explicitly selects version 1.

## Semantics (aggregation version 1)

Supported derived intervals: 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1w. Fixed UTC boundaries, with weekly intervals anchored to Monday 00:00 UTC. Official exchange comparison remains pending. All intervals are calculated directly from validated canonical 1m candles in a single pass; month partition boundaries do not reset aggregators.

- Open/close: first/last observed minute prices. High/low: exact integer extremes. Sum volumes and trade counts using Python integers; reject int64 overflow.
- Keep first_input_ms, last_input_ms, high_source_ms and low_source_ms. Equal wick ties refer to the earliest observed constituent minute. This is an aggregation convention, not a structural-event tie-breaking rule or an assertion about tick-time order.
- Nominal open_time_ms, inclusive close_time_ms and exclusive available_at_ms refer to the scheduled bucket interval, not actual network receipt. For a nonclosed bucket the nominal availability is in the future.
- is_closed means the interval boundary has been reached at the explicit as-of cutoff. is_complete additionally requires every expected minute. Observed OHLC in incomplete intervals is for inspection, not an ordinary confirmed market-engine input.
- No empty bucket is fabricated. Missing full intervals can be inferred from parent gap metadata. No partial input minute with availability after the cutoff contributes. Optional include_open returns an observed, nonclosed final bucket. No future candles may be consumed into an earlier prefix.
- aggregate_many guarantees ordering within each timeframe; its interleaved output is not a cross-timeframe event stream. The later chronological coordinator must explicitly order simultaneous boundaries and handle gaps.

## Storage

Build only from an explicitly selected canonical fingerprint. Revalidate manifest identity, partition inventory, physical hashes, exact row digests, source ordering and availability before use. Derived records retain the original integer scales; all columns are Int64 except the two Boolean status fields. Monthly partitions are assigned by nominal bucket open; a weekly bucket can span two calendar months without being split.

Output: processed/derived/<parent_fingerprint>/<derived_fingerprint>/<interval>/YYYY-MM.parquet plus manifest.json.

The derived fingerprint includes the parent identity, versioned aggregation policy, cutoff, intervals, column order and logical partition hashes. Each output partition is read back and verified. Publish by same-filesystem directory rename after each timeframe accounts for every parent row. Existing output is verified and reused, not overwritten. As in canonical storage, concurrent writers are not coordinated and atomic visibility is not guaranteed crash durability.

## Build locally

From backend/ with an already generated lock:

```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.storage.derived --dataset-root "$DATASET_ROOT" --dataset-fingerprint "$CANONICAL_FINGERPRINT" --aggregation-version 1
```

Run the build twice and compare derived fingerprints; the second should report reused=true. Keep all generated datasets outside Git.

## Expected counts for the established canonical coverage

These are calculated expectations from UTC boundaries and the known single missing minute, not an executed full derived build.

| Interval | Observed buckets | Complete | Incomplete |
|---|---:|---:|---:|
| 5m | 742825 | 742823 | 2 |
| 15m | 247609 | 247607 | 2 |
| 30m | 123805 | 123803 | 2 |
| 1h | 61903 | 61901 | 2 |
| 2h | 30952 | 30950 | 2 |
| 4h | 15476 | 15475 | 1 |
| 1d | 2580 | 2579 | 1 |
| 1w | 370 | 368 | 2 |

All buckets except the final weekly bucket are closed at 2026-10-01 00:00 UTC. Incomplete buckets arise from launch-day coverage, the known 2019-09-08 19:00 UTC gap, and the final nonclosed week. For 4h and 1d the gap and partial launch coverage fall within the same bucket.

## Validation evidence

Isolated Linux Python 3.13.5: ran 15 new tests, 14 passed, 1 real derived Parquet round-trip skipped (Polars unavailable). Tests use exact committed Candle1m and canonical helper files; the unrelated raw audit import was stubbed in the isolated fixture. Four storage transaction tests use a synthetic codec, not real Parquet. Full target macOS suite (45 tests), real full derived build/reuse, and official higher-timeframe comparisons remain pending.
