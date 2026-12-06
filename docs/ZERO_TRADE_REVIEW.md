# Zero-trade price geometry review (Stage 1A.7)

> **Status update (2026-12-07):** The investigation led to separate V2 trade-aware geometry and direct source-quality evidence. Both original V1 and V2 retained; review not equivalent to research-source acceptance. See STAGE1A_CHECKPOINT.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

Status: open aggregation semantics issue; no data or aggregation policy changed.

## Evidence
Target Mac, commit 26aa089: 65/65 tests; 85/85 canonical and 680/680 derived partitions verified; 42/42 reference candles present and complete; 42/42 activity and independent constituent comparisons matched; 41/42 official OHLC matched. Reference file SHA-256: 4f753652d5dcc8dc51b0baaacd8808e6320ef2d84a5d29535b697622a897719c.

Mismatch: BTCUSDT USD-M 4h candle opening at 1567987200000 (2019-09-09 00:00 UTC). Fresh Binance /fapi/v1/klines requests for that 4h interval and all 240 1m constituents confirmed the discrepancy. First 171 minutes had zero trades, last 69 were active. Official OHLC agrees exactly with the first active open, maximum active high, minimum active low and last active close; all five activity fields also agree. Aggregating all observed minute prices instead includes a stale carried open and high. This establishes the cause for this specific sample, not a universal exchange aggregation specification.

The canonical 1m dataset and version-1 derived dataset remain immutable. The previous derived fingerprint identifies observed-minute geometry, not universally exchange-equivalent trade geometry. Do not whitelist the mismatch or relax exact comparison.

## Next diagnostic
Read-only zero_trade_audit examines every canonical row, detects zero trades separately from zero base volume, checks nonflat inactive candles, and enumerates affected buckets in all eight intervals. For each mixed bucket it compares all observed prices with active-minute prices, including wick timestamps. Entirely inactive buckets have no active-trade geometry; their exchange behavior requires separate verification. Diagnostic output is not a replacement dataset.

From backend/ with all three dataset environment variables set:

```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.market_data.zero_trade_audit \
  --dataset-root "$DATASET_ROOT" \
  --canonical-fingerprint "$CANONICAL_FINGERPRINT" \
  --derived-fingerprint "$DERIVED_FINGERPRINT" \
  > "$DATASET_ROOT/zero_trade_audit.json"
```

Five pure-Python diagnostic tests passed locally; full real-data diagnostic remains pending on target Mac. Use the output to select additional official samples, including all-inactive intervals and mixed intervals, before adopting a versioned trade-aware policy. Preserve observed coverage independently of active-trade counts. Do not modify raw data, backfill missing minutes, or implicitly suppress zero-volume candles.

Stage 1A.8 acceptance blocked until the price semantics are decided, implemented and independently validated. No market engine changes.
