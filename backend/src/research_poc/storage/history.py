"""Bounded, replay-safe reads from explicitly selected immutable datasets."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_PAGE = 5000
MAX_INT64 = (1 << 63) - 1
MINUTE_MS = 60000
INTERVALS = {"5m": 5, "15m": 15, "30m": 30, "1h": 60, "2h": 120,
             "4h": 240, "1d": 1440, "1w": 10080}
CANONICAL_COLUMNS = tuple("open_time_ms close_time_ms open_price_units high_price_units low_price_units close_price_units base_volume_units quote_volume_units trade_count taker_buy_base_units taker_buy_quote_units available_at_ms".split())
DERIVED_COLUMNS = (CANONICAL_COLUMNS[:2] + ("available_at_ms",) + CANONICAL_COLUMNS[2:-1] +
                   tuple("first_input_ms last_input_ms high_source_ms low_source_ms observed_count expected_count is_closed is_complete".split()))


def _fingerprint(identity):
    return hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def _hash_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("invalid dataset fingerprint")
    return value


def _manifest(directory, key, derived):
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("invalid dataset directory")
    path = directory / "manifest.json"
    if path.is_symlink():
        raise ValueError("manifest is a symlink")
    manifest = json.loads(path.read_text())
    identity = manifest["identity"]
    if manifest["dataset_fingerprint"] != key or _fingerprint(identity) != key:
        raise ValueError("manifest fingerprint mismatch")
    columns = DERIVED_COLUMNS if derived else CANONICAL_COLUMNS
    if identity["columns"] != list(columns) or manifest["storage"]["format"] != "parquet":
        raise ValueError("unsupported column schema or storage")
    if derived:
        if type(identity["aggregation_version"]) is not int or identity["aggregation_version"] not in (1, 2) or identity["intervals"] != INTERVALS:
            raise ValueError("unsupported aggregation policy")
    elif identity["manifest_version"] != 1 or identity["audit"]["schema_version"] != 1:
        raise ValueError("unsupported canonical schema")
    logical = identity["partitions"]
    physical = manifest["storage"]["partitions"]
    names = [p["file"] for p in logical]
    if not names or len(set(names)) != len(names) or names != [p["file"] for p in physical]:
        raise ValueError("partition inventory mismatch")
    partitions = {}
    for info, stored in zip(logical, physical):
        name = info["file"]
        pattern = r"[0-9]{4}-(0[1-9]|1[0-2])\.parquet"
        tf = name.split("/", 1)[0] if derived else "1m"
        if derived:
            if tf not in INTERVALS:
                raise ValueError("invalid derived timeframe")
            pattern = re.escape(tf) + "/" + pattern
        if not re.fullmatch(pattern, name):
            raise ValueError("invalid partition path")
        first, last = info["first_ms"], info["last_ms"]
        if (type(first) is not int or type(last) is not int or not 0 <= first <= last <= MAX_INT64
                or type(info["rows"]) is not int or info["rows"] <= 0):
            raise ValueError("invalid partition bounds")
        partitions.setdefault(tf, []).append((info, stored))
    for group in partitions.values():
        if any(a[0]["last_ms"] >= b[0]["first_ms"] for a, b in zip(group, group[1:])):
            raise ValueError("overlapping or unordered partitions")
    if set(partitions) != (set(INTERVALS) if derived else {"1m"}):
        raise ValueError("missing timeframe partitions")
    return identity, partitions


class ParquetReader:
    def read(self, path, derived, start, end, cutoff, direction, limit, include_incomplete):
        import polars as pl
        columns = DERIVED_COLUMNS if derived else CANONICAL_COLUMNS
        schema = {name: pl.Boolean if name in ("is_closed", "is_complete") else pl.Int64
                  for name in columns}
        scan = pl.scan_parquet(path)
        if list(scan.collect_schema().items()) != list(schema.items()):
            raise ValueError("unexpected Parquet schema")
        predicate = ((pl.col("open_time_ms") >= start) & (pl.col("open_time_ms") < end) &
                     (pl.col("available_at_ms") <= cutoff))
        if derived:
            predicate &= pl.col("is_closed")
            if not include_incomplete:
                predicate &= pl.col("is_complete")
        return (scan.filter(predicate).sort("open_time_ms", descending=direction == "backward")
                .limit(limit).collect().rows(named=True))


class HistoryStore:
    """Manifest-bound store; no implicit latest dataset and no open-bar replay."""

    def __init__(self, root, canonical_key, derived_key=None, reader=None):
        root = Path(root).resolve(strict=True)
        self.canonical_key = _key(canonical_key)
        self.derived_key = _key(derived_key) if derived_key is not None else None
        canonical = root / "processed/canonical/1m" / self.canonical_key
        identity, self.canonical_parts = _manifest(canonical, self.canonical_key, False)
        audit = identity["audit"]
        if not audit["matches_known_baseline"] or type(audit["last_ms"]) is not int:
            raise ValueError("unverified canonical baseline")
        self.cutoff = audit["last_ms"] + MINUTE_MS
        self.canonical_dir = canonical
        self.derived_parts = {}
        self.aggregation_version = None
        if self.derived_key is not None:
            self.derived_dir = root / "processed/derived" / self.canonical_key / self.derived_key
            ident, self.derived_parts = _manifest(self.derived_dir, self.derived_key, True)
            self.aggregation_version = ident["aggregation_version"]
            if ident["parent_fingerprint"] != self.canonical_key or ident["cutoff_ms"] != self.cutoff:
                raise ValueError("derived parent or cutoff mismatch")
        self.reader = ParquetReader() if reader is None else reader

    def query(self, interval, *, start_ms, end_ms, as_of_ms, limit=1500,
              direction="backward", cursor_ms=None, include_incomplete=False):
        """Open-time range [start,end), exclusive cursor, ascending response rows."""
        if interval not in ("1m", *INTERVALS):
            raise ValueError("unsupported timeframe")
        for value in (start_ms, end_ms, as_of_ms):
            if type(value) is not int or not 0 <= value <= MAX_INT64:
                raise ValueError("invalid time bound")
        if start_ms >= end_ms or type(limit) is not int or not 1 <= limit <= MAX_PAGE:
            raise ValueError("invalid range or page limit")
        if direction not in ("forward", "backward") or type(include_incomplete) is not bool:
            raise ValueError("invalid query options")
        if cursor_ms is not None:
            if type(cursor_ms) is not int or not start_ms <= cursor_ms < end_ms:
                raise ValueError("cursor outside requested range")
            if direction == "forward":
                start_ms = cursor_ms + 1
            else:
                end_ms = cursor_ms
        cutoff = min(as_of_ms, self.cutoff)
        end_ms = min(end_ms, cutoff)
        derived = interval != "1m"
        if derived and self.derived_key is None:
            raise ValueError("derived dataset fingerprint required")
        directory = self.derived_dir if derived else self.canonical_dir
        group = (self.derived_parts if derived else self.canonical_parts)[interval]
        rows = []
        scanned = 0
        if start_ms < end_ms:
            for logical, physical in (reversed(group) if direction == "backward" else group):
                if logical["last_ms"] < start_ms or logical["first_ms"] >= end_ms:
                    continue
                path = directory / logical["file"]
                if path.resolve() != path or path.stat().st_size != physical["bytes"] or _hash_file(path) != physical["sha256"]:
                    raise ValueError(f"partition byte mismatch: {logical['file']}")
                scanned += 1
                remaining = limit + 1 - len(rows)
                batch = self.reader.read(path, derived, start_ms, end_ms, cutoff, direction, remaining, include_incomplete)
                if len(batch) > remaining:
                    raise ValueError("reader exceeded page limit")
                for row in batch:
                    t = row["open_time_ms"]
                    if (not start_ms <= t < end_ms or row["available_at_ms"] > cutoff
                            or (derived and (not row["is_closed"] or
                                (not include_incomplete and not row["is_complete"])) )):
                        raise ValueError("reader returned ineligible candle")
                    if rows and ((t <= rows[-1]["open_time_ms"]) if direction == "forward" else
                                 (t >= rows[-1]["open_time_ms"])):
                        raise ValueError("reader returned unordered candles")
                    if not derived:
                        row = {**row, "first_input_ms": t, "last_input_ms": t,
                               "high_source_ms": t, "low_source_ms": t,
                               "observed_count": 1, "expected_count": 1,
                               "is_closed": True, "is_complete": True}
                    rows.append(row)
                if len(rows) > limit:
                    break
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_cursor = rows[-1]["open_time_ms"] if has_more else None
        if direction == "backward":
            rows.reverse()
        return {"interval": interval, "dataset_fingerprint": self.derived_key if derived else self.canonical_key,
                "aggregation_version": self.aggregation_version if derived else None,
                "as_of_ms": cutoff, "rows": rows, "has_more": has_more,
                "next_cursor_ms": next_cursor, "partitions_read": scanned}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--canonical-fingerprint", required=True)
    parser.add_argument("--derived-fingerprint")
    parser.add_argument("--interval", required=True)
    for name in ("start-ms", "end-ms", "as-of-ms"):
        parser.add_argument("--" + name, required=True, type=int)
    parser.add_argument("--limit", type=int, default=1500)
    parser.add_argument("--direction", choices=("forward", "backward"), default="backward")
    parser.add_argument("--cursor-ms", type=int)
    parser.add_argument("--include-incomplete", action="store_true")
    args = parser.parse_args()
    store = HistoryStore(args.dataset_root, args.canonical_fingerprint, args.derived_fingerprint)
    print(json.dumps(store.query(args.interval, start_ms=args.start_ms, end_ms=args.end_ms,
                                as_of_ms=args.as_of_ms, limit=args.limit, direction=args.direction,
                                cursor_ms=args.cursor_ms, include_incomplete=args.include_incomplete), indent=2))


if __name__ == "__main__":
    main()
