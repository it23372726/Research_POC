# Canonical candle schema v1

> **Status update (2026-12-07):** The exact scaled integer contract has been exercised on the complete canonical history and V2 derived store. Historical tick size remains a separate open reference-policy decision. See DATA_POLICY.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

A Candle1m is a complete observed exchange candle, with immutable nonnegative signed-int64 fields. Missing minutes are represented separately, never fabricated.

| Field(s) | Representation |
|---|---|
| open_time_ms | UTC epoch milliseconds, aligned to 60000 |
| close_time_ms | Inclusive source close, open + 59999 |
| available_at_ms | Derived open + 60000, historical completion boundary |
| open/high/low/close_price_units | USDT x 100 |
| base_volume_units, taker_buy_base_units | BTC x 1000 |
| quote_volume_units, taker_buy_quote_units | USDT x 100000 |
| trade_count | Integer |

The source ignore column is retained in immutable raw files, not in the canonical candle. The availability boundary is not actual measured network latency.

## Precision audit (2026-12-04)
Re-inspected all 196 uploaded files and verified their accompanying hashes. 3,714,122 rows. Maximum meaningful fractional digits: OHLC 2; base volumes 3; quote volumes 5. Max whole-part digits: prices 6; base volumes 5; quote volume 10; taker-buy quote 9. All observed fields fit signed int64 at these scales. Aggregate sums must also be checked for overflow. This is storage precision, not the exchange's historical tick-size policy. More precise future values require a versioned schema, not implicit rounding.

Parsing accepts exact decimal strings or integers; floats, malformed text, excess meaningful fractional precision and int64 overflow are rejected. Geometry, minute alignment, inclusive close time and taker volumes are validated. Zero-volume candles are permitted. Source ordering, completeness, checksums, source intervals and provenance belong to the ingestion layer.
