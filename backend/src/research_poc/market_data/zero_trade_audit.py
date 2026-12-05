"""Read-only diagnostic of carried prices; not an aggregation policy change."""
import argparse
import json
from pathlib import Path

PRICE_FIELDS = ("open_price_units", "high_price_units", "low_price_units", "close_price_units")
GEOMETRY_FIELDS = PRICE_FIELDS + ("high_source_ms", "low_source_ms")


def geometry(rows):
    if not rows:
        return None
    high = max(rows, key=lambda row: row["high_price_units"])
    low = min(rows, key=lambda row: row["low_price_units"])
    return dict(open_price_units=rows[0]["open_price_units"],
                high_price_units=high["high_price_units"],
                low_price_units=low["low_price_units"],
                close_price_units=rows[-1]["close_price_units"],
                high_source_ms=high["open_time_ms"], low_source_ms=low["open_time_ms"])


def compare_geometry(rows):
    if not rows:
        raise ValueError("empty observed bucket")
    times = [row["open_time_ms"] for row in rows]
    if times != sorted(set(times)):
        raise ValueError("unordered or duplicate inputs")
    active = [row for row in rows if row["trade_count"] > 0]
    observed = geometry(rows)
    traded = geometry(active)
    differences = [] if traded is None else [k for k in GEOMETRY_FIELDS if observed[k] != traded[k]]
    return dict(observed_count=len(rows), traded_count=len(active),
                observed=observed, traded=traded, differing_fields=differences)


def audit(root, canonical_key, derived_key):
    from research_poc.core.candles import MINUTE_MS
    from research_poc.market_data.aggregation import INTERVALS, bucket_open
    from research_poc.market_data.validation import minute_rows
    from research_poc.storage.canonical import ParquetCodec
    from research_poc.storage.derived import parent_manifest, parent_candles
    from research_poc.storage.history import HistoryStore

    store = HistoryStore(root, canonical_key, derived_key)
    manifest = parent_manifest(store.canonical_dir, canonical_key)
    zero_times = []
    zero_base = inconsistent_activity = nonflat_zero = 0
    for candle in parent_candles(store.canonical_dir, manifest, ParquetCodec()):
        zero_base += candle.base_volume_units == 0
        inconsistent_activity += (candle.trade_count == 0) != (candle.base_volume_units == 0)
        if candle.trade_count == 0:
            zero_times.append(candle.open_time_ms)
            nonflat_zero += len({candle.open_price_units, candle.high_price_units,
                                 candle.low_price_units, candle.close_price_units}) != 1
    summary = {}
    for tf, minutes in INTERVALS.items():
        starts = sorted({bucket_open(t, tf) for t in zero_times})
        price_changes, provenance_changes, inactive = [], [], []
        incomplete = 0
        for start in starts:
            end = start + minutes * MINUTE_MS
            rows = list(minute_rows(store, start, min(end, store.cutoff)))
            result = compare_geometry(rows)
            incomplete += len(rows) != minutes or end > store.cutoff
            if result["traded"] is None:
                inactive.append(start)
            elif any(k in PRICE_FIELDS for k in result["differing_fields"]):
                price_changes.append(dict(open_time_ms=start, **result))
            elif result["differing_fields"]:
                provenance_changes.append(start)
        summary[tf] = dict(affected_buckets=len(starts), incomplete_buckets=incomplete,
                           price_change_count=len(price_changes),
                           provenance_only_change_count=len(provenance_changes),
                           all_inactive_count=len(inactive), price_changes=price_changes,
                           provenance_only_starts_ms=provenance_changes, all_inactive_starts_ms=inactive)
    return dict(canonical_fingerprint=canonical_key, derived_fingerprint=derived_key,
                zero_trade_minutes=len(zero_times), zero_base_volume_minutes=zero_base,
                trade_volume_status_disagreements=inconsistent_activity,
                nonflat_zero_trade_minutes=nonflat_zero,
                first_zero_trade_ms=zero_times[0] if zero_times else None,
                last_zero_trade_ms=zero_times[-1] if zero_times else None,
                timeframes=summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--canonical-fingerprint", required=True)
    parser.add_argument("--derived-fingerprint", required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.dataset_root, args.canonical_fingerprint, args.derived_fingerprint), indent=2))


if __name__ == "__main__":
    main()
