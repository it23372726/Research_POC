"""Presentation-only developing candles, rebuilt from closed canonical minutes."""
from dataclasses import asdict

from research_poc.core.candles import Candle1m, MINUTE_MS
from research_poc.market_data.aggregation import INTERVALS, aggregate_many, bucket_open


def developing_at(view, interval, as_of_ms):
    """Return a separate partial observation, never a completed engine input."""
    store = view.store
    cutoff = min(as_of_ms, store.cutoff)
    result = {"interval": interval, "as_of_ms": cutoff,
              "canonical_fingerprint": store.canonical_key,
              "derived_fingerprint": store.derived_key,
              "aggregation_version": store.aggregation_version,
              "quality_fingerprint": view.quality_fingerprint,
              "developing": None}
    if interval == "1m":
        return result
    if interval not in INTERVALS:
        raise ValueError("unsupported interval")
    start = bucket_open(cutoff, interval)
    if start == cutoff:
        return result
    rows, qualities = [], set()
    cursor = None
    while True:
        page = view.query("1m", start_ms=start, end_ms=cutoff, as_of_ms=cutoff,
                          direction="forward", limit=5000, cursor_ms=cursor,
                          include_incomplete=True)
        for row, annotation in zip(page["rows"], page["inspection_metadata"]["annotations"], strict=True):
            candle = Candle1m(**{name: row[name] for name in Candle1m.__dataclass_fields__})
            if candle.available_at_ms > cutoff or not start <= candle.open_time_ms < cutoff:
                raise ValueError("future or unrelated minute in developing candle")
            rows.append(candle)
            qualities.add(annotation["source_quality"])
        if not page["has_more"]:
            break
        new_cursor = page["next_cursor_ms"]
        if type(new_cursor) is not int or (cursor is not None and new_cursor <= cursor):
            raise ValueError("nonadvancing replay cursor")
        cursor = new_cursor
    if not rows:
        return result
    aggregates = list(aggregate_many(rows, [interval], cutoff_ms=cutoff, include_open=True,
                                    aggregation_version=store.aggregation_version))
    if len(aggregates) != 1 or aggregates[0][1].is_closed:
        raise ValueError("unexpected developing aggregate")
    row = asdict(aggregates[0][1])
    elapsed = (cutoff-start)//MINUTE_MS
    quality = ("source_disagreement" if "source_disagreement" in qualities else
               "unverified_source_window" if "unverified_source_window" in qualities else "not_flagged")
    result["developing"] = {"row": row, "observed_through_ms": rows[-1].available_at_ms,
                            "elapsed_expected_count": elapsed,
                            "prefix_complete": len(rows) == elapsed,
                            "annotation": {"open_time_ms": start, "source_quality": quality,
                                           "has_trades": row["trade_count"] > 0}}
    return result
