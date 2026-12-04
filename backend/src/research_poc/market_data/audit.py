"""Read-only full-history audit; reports gaps without creating candles."""

import argparse
from collections import Counter
import json
from pathlib import Path

from research_poc.core.candles import MINUTE_MS, SCHEMA_VERSION
from research_poc.market_data.sources import START, END, discover, epoch_ms, read_source

KNOWN_GAP = 1567969200000


def audit_dataset(root: Path, on_source=None) -> dict:
    files = []
    gaps = []
    formats = Counter()
    count = zero_volume = 0
    start, end = epoch_ms(START), epoch_ms(END)
    cursor = start
    first = last = None
    for source in discover(root):
        verified = read_source(root, source)
        formats[verified.format] += 1
        rows = verified.candles
        for row in rows:
            t = row.open_time_ms
            if t < cursor:
                raise ValueError(f"global duplicate or unordered timestamp: {t}")
            if t > cursor:
                gaps.append({"start_ms": cursor, "end_ms": t, "missing": (t - cursor) // MINUTE_MS})
            cursor = t + MINUTE_MS
            if first is None:
                first = t
            last = t
            zero_volume += row.base_volume_units == 0
        count += len(rows)
        if on_source is not None:
            on_source(verified)
        files.append({"path": source.path, "kind": source.kind, "format": verified.format,
                      "sha256": verified.sha256, "checksum_sha256": verified.checksum_sha256,
                      "checksum_authority": verified.checksum_authority,
                      "expected_start_ms": source.start_ms, "expected_end_ms": source.end_ms,
                      "rows": len(rows), "first_ms": rows[0].open_time_ms, "last_ms": rows[-1].open_time_ms})
    if cursor < end:
        gaps.append({"start_ms": cursor, "end_ms": end, "missing": (end - cursor) // MINUTE_MS})
    expected = (end - start) // MINUTE_MS
    missing = sum(gap["missing"] for gap in gaps)
    if count + missing != expected:
        raise ValueError("global coverage accounting mismatch")
    return {"schema_version": SCHEMA_VERSION, "symbol": "BTCUSDT", "market": "usd_m_perpetual",
            "interval": "1m", "expected_rows": expected, "rows": count, "missing_rows": missing,
            "first_ms": first, "last_ms": last, "zero_volume_rows": zero_volume,
            "formats": dict(formats), "gaps": gaps, "sources": files,
            "matches_known_baseline": count == 3714122 and gaps == [
                {"start_ms": KNOWN_GAP, "end_ms": KNOWN_GAP + MINUTE_MS, "missing": 1}]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = audit_dataset(args.dataset_root)
    except ValueError as exc:
        parser.exit(1, f"Audit failed: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["matches_known_baseline"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
