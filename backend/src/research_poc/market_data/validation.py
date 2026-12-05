"""Offline reference comparisons and local historical query benchmarks."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
from time import perf_counter

PRICE_FIELDS = ("open_price_units", "high_price_units", "low_price_units", "close_price_units")
ACTIVITY_FIELDS = ("base_volume_units", "quote_volume_units", "trade_count",
                   "taker_buy_base_units", "taker_buy_quote_units")
MINUTES = {"5m": 5, "15m": 15, "30m": 30, "1h": 60, "2h": 120,
           "4h": 240, "1d": 1440, "1w": 10080}
M = 60000
DEFAULT_REFERENCE = Path(__file__).resolve().parents[3] / "tests/fixtures/binance_reference_hashes.json"


def field_hash(row, names):
    values = [row[name] for name in names]
    if any(type(value) is not int for value in values):
        raise ValueError("reference fields must be exact integers")
    return hashlib.sha256(",".join(map(str, values)).encode("ascii")).hexdigest()


def minute_rows(store, start, end):
    cursor = None
    while True:
        page = store.query("1m", start_ms=start, end_ms=end, as_of_ms=end,
                           direction="forward", limit=5000, cursor_ms=cursor)
        yield from page["rows"]
        if not page["has_more"]:
            break
        next_cursor = page["next_cursor_ms"]
        if type(next_cursor) is not int or (cursor is not None and next_cursor <= cursor):
            raise ValueError("nonadvancing minute cursor")
        cursor = next_cursor


def reduce_minutes(rows, start, end, aggregation_version=2):
    """Independent simple reference reducer, not the production aggregator."""
    rows = list(rows)
    if not rows:
        return None
    times = [r["open_time_ms"] for r in rows]
    if times != sorted(set(times)) or any(t % M or not start <= t < end for t in times):
        raise ValueError("invalid constituent minute timestamps")
    if type(aggregation_version) is not int or aggregation_version not in (1, 2):
        raise ValueError("unsupported aggregation version")
    price_rows = ([r for r in rows if r["trade_count"] > 0] or rows) if aggregation_version == 2 else rows
    high = max(price_rows, key=lambda r: r["high_price_units"])
    low = min(price_rows, key=lambda r: r["low_price_units"])
    n = (end - start) // M
    return {"open_time_ms": start, "close_time_ms": end-1, "available_at_ms": end,
            "open_price_units": price_rows[0]["open_price_units"],
            "high_price_units": high["high_price_units"],
            "low_price_units": low["low_price_units"],
            "close_price_units": price_rows[-1]["close_price_units"],
            **{name: sum(r[name] for r in rows) for name in ACTIVITY_FIELDS},
            "high_source_ms": high["open_time_ms"], "low_source_ms": low["open_time_ms"],
            "first_input_ms": times[0], "last_input_ms": times[-1],
            "observed_count": len(rows), "expected_count": n,
            "is_closed": True, "is_complete": len(rows) == n}


def compare_references(store, fixture):
    if (fixture.get("version"), fixture.get("symbol"), fixture.get("market")) != (1, "BTCUSDT", "usd_m_perpetual"):
        raise ValueError("unsupported reference fixture")
    results = []
    seen = set()
    for req in fixture["requests"]:
        tf, start, end = req["interval"], req["start_ms"], req["end_ms"]
        width = MINUTES[tf] * M
        samples = req["samples"]
        if (not 0 < len(samples) <= 5000 or end-start != width*len(samples)
                or req["limit"] != len(samples)
                or [s["open_time_ms"] for s in samples] != list(range(start, end, width))):
            raise ValueError("invalid reference request coverage")
        page = store.query(tf, start_ms=start, end_ms=end, as_of_ms=end,
                           limit=len(samples), direction="forward", include_incomplete=True)
        actual = {r["open_time_ms"]: r for r in page["rows"]}
        for ref in samples:
            t = ref["open_time_ms"]
            if (tf, t) in seen:
                raise ValueError("duplicate reference sample")
            seen.add((tf, t))
            row = actual.get(t)
            expected = reduce_minutes(minute_rows(store, t, t+width), t, t+width,
                                      getattr(store, "aggregation_version", 2))
            result = {"interval": tf, "open_time_ms": t, "present": row is not None,
                      "complete": bool(row and row["is_complete"]), "prices_match": False,
                      "activity_matches": False, "constituents_match": False, "differing_fields": []}
            if row is not None:
                result["prices_match"] = field_hash(row, PRICE_FIELDS) == ref["price_sha256"]
                result["activity_matches"] = field_hash(row, ACTIVITY_FIELDS) == ref["activity_sha256"]
                result["differing_fields"] = ([k for k, v in expected.items() if row.get(k) != v]
                                                if expected is not None else ["no_constituent_rows"])
                result["constituents_match"] = not result["differing_fields"]
            results.append(result)
    if not results:
        raise ValueError("empty reference fixture")
    keys = ("present", "complete", "prices_match", "activity_matches", "constituents_match")
    return {"samples": len(results), **{k: sum(r[k] for r in results) for k in keys},
            "all_match": all(all(r[k] for k in keys) for r in results),
            "mismatches": [r for r in results if not all(r[k] for k in keys)]}


def benchmark(store, repeats=10):
    if type(repeats) is not int or not 1 <= repeats <= 100:
        raise ValueError("invalid benchmark repetitions")
    # Windows across the April/May 2024 boundary; 1500-row requests.
    start, end = 1711929600000, 1714780800000
    results = []
    for tf in ("1m", "15m", "4h"):
        for direction in ("forward", "backward"):
            args = dict(start_ms=start, end_ms=end, as_of_ms=end, limit=1500, direction=direction)
            store.query(tf, **args)  # unmeasured warm-up
            timings = []
            for _ in range(repeats):
                t0 = perf_counter()
                page = store.query(tf, **args)
                timings.append((perf_counter()-t0)*1000)
            results.append({"interval": tf, "direction": direction, "repeats": repeats,
                            "rows": len(page["rows"]), "partitions_read": page["partitions_read"],
                            "median_ms": round(statistics.median(timings), 3),
                            "max_ms": round(max(timings), 3)})
    return results


def full_integrity(store):
    from research_poc.storage.canonical import ParquetCodec, verify_published
    from research_poc.storage.derived import DerivedCodec, verify_existing
    parent = json.loads((store.canonical_dir / "manifest.json").read_text())
    child = json.loads((store.derived_dir / "manifest.json").read_text())
    if (parent["dataset_fingerprint"] != store.canonical_key or
            child["dataset_fingerprint"] != store.derived_key):
        raise ValueError("manifest changed after store selection")
    verify_published(store.canonical_dir, parent["identity"], ParquetCodec())
    verify_existing(store.derived_dir, child["identity"], DerivedCodec())
    return {"canonical_partitions_verified": len(parent["identity"]["partitions"]),
            "derived_partitions_verified": len(child["identity"]["partitions"])}


def main():
    from research_poc.storage.history import HistoryStore
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--canonical-fingerprint", required=True)
    parser.add_argument("--derived-fingerprint", required=True)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--benchmark-repeats", type=int, default=10)
    args = parser.parse_args()
    store = HistoryStore(args.dataset_root, args.canonical_fingerprint, args.derived_fingerprint)
    fixture = json.loads(args.reference.read_text())
    report = {"canonical_fingerprint": store.canonical_key, "derived_fingerprint": store.derived_key,
              "reference_file_sha256": hashlib.sha256(args.reference.read_bytes()).hexdigest(),
              "integrity": full_integrity(store), "reference_comparison": compare_references(store, fixture),
              "warm_query_benchmarks": benchmark(store, args.benchmark_repeats)}
    print(json.dumps(report, indent=2))
    return 0 if report["reference_comparison"]["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
