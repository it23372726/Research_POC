"""Targeted read-only cross-check of Binance REST and pinned local data.

Run on the development machine, using system curl with normal TLS verification.
No raw or processed data is written. No credentials are required.
"""
import argparse
import hashlib
import json
from math import lcm
from pathlib import Path
import subprocess
from urllib.parse import urlencode

from research_poc.core.candles import parse_units
from research_poc.market_data.validation import ACTIVITY_FIELDS, PRICE_FIELDS
from research_poc.market_data.zero_trade_audit import geometry
from research_poc.storage.canonical import file_hash
from research_poc.storage.history import HistoryStore

M = 60000
CASES = (
    ("2019-09-09 launch", 1567987200000, 240, ("15m", "1h", "2h", "4h")),
    ("2023-11-10", 1699632000000, 240, ("15m", "1h", "4h")),
    ("2024-10-28", 1730145600000, 240, ("15m", "1h", "2h", "4h")),
    ("2025-08-29", 1756448100000, 30, ("5m", "15m", "30m")),
)
WIDTHS = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "2h": 120, "4h": 240}
FIELDS = ("open_time_ms", "close_time_ms") + PRICE_FIELDS + ACTIVITY_FIELDS
ENDPOINT = "https://fapi.binance.com/fapi/v1/klines"
ARCHIVE = "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1m/"


def fetch(url):
    result = subprocess.run(["/usr/bin/curl", "--fail", "--silent", "--show-error",
                             "--location", "--connect-timeout", "15", "--max-time", "60", url],
                            capture_output=True, check=True)
    return result.stdout


def normalize(row):
    if not isinstance(row, list) or len(row) != 12:
        raise ValueError("invalid Binance row")
    indices = (0, 6, 1, 2, 3, 4, 5, 7, 8, 9, 10)
    scales = (0, 0, 2, 2, 2, 2, 3, 5, 0, 3, 5)
    return {k: parse_units(row[i], n) for k, i, n in zip(FIELDS, indices, scales)}


def aligned_window(start, end, intervals):
    """Expand a diagnostic window to full UTC buckets for all its intervals."""
    if type(start) is not int or type(end) is not int or not 0 <= start < end:
        raise ValueError("invalid diagnostic window")
    intervals = tuple(intervals)
    if not intervals or any(tf not in WIDTHS for tf in intervals):
        raise ValueError("invalid diagnostic intervals")
    width = lcm(*(WIDTHS[tf] * M for tf in intervals))
    return start // width * width, (end + width - 1) // width * width


def api_rows(tf, start, end):
    width = WIDTHS[tf] * M
    context = f"{tf} [{start}, {end}) UTC ms"
    if not 0 <= start < end or start % width or end % width:
        raise ValueError(f"unaligned Binance request: {context}")
    if not 1 <= (end-start)//width <= 1500:
        raise ValueError(f"invalid Binance request limit: {context}")
    query = urlencode(dict(symbol="BTCUSDT", interval=tf, startTime=start,
                           endTime=end-1, limit=(end-start)//width))
    payload = fetch(ENDPOINT + "?" + query)
    body = json.loads(payload)
    if not isinstance(body, list):
        raise ValueError(f"non-array Binance response: {context}")
    rows = [normalize(row) for row in body]
    times = [row["open_time_ms"] for row in rows]
    if times != sorted(set(times)):
        raise ValueError(f"duplicate or unordered Binance response: {context}")
    for row in rows:
        t, close = row["open_time_ms"], row["close_time_ms"]
        if not start <= t < end or t % width or close != t + width - 1:
            raise ValueError(f"unexpected Binance response time bounds: {context}; open={t}, close={close}")
    return rows, hashlib.sha256(payload).hexdigest()


def compare_rows(local, remote):
    a, b = ({r["open_time_ms"]: r for r in rows} for rows in (local, remote))
    differences = []
    for t in sorted(a.keys() | b.keys()):
        if t not in a or t not in b:
            differences.append(dict(open_time_ms=t, local_present=t in a, remote_present=t in b))
            continue
        fields = [k for k in FIELDS if a[t][k] != b[t][k]]
        if fields:
            differences.append(dict(open_time_ms=t, fields=fields,
                                    local={k: a[t][k] for k in fields},
                                    remote={k: b[t][k] for k in fields}))
    return dict(local_rows=len(local), remote_rows=len(remote),
                differing_rows=len(differences), first_differences=differences[:5],
                local_zero_trades=sum(r["trade_count"] == 0 for r in local),
                remote_zero_trades=sum(r["trade_count"] == 0 for r in remote))


def summarize(rows):
    active = [r for r in rows if r["trade_count"] > 0]
    return dict(rows=len(rows), active_minutes=len(active),
                observed=geometry(rows), traded=geometry(active),
                activity={k: sum(r[k] for r in rows) for k in ACTIVITY_FIELDS})


def matches(summary, official, key):
    if official is None or summary[key] is None:
        return None
    return all(summary[key][k] == official[k] for k in PRICE_FIELDS)


def inspect_bucket(start, end, local, remote, official):
    a, b = (summarize([r for r in rows if start <= r["open_time_ms"] < end])
            for rows in (local, remote))
    return dict(open_time_ms=start, local_minutes=a, remote_minutes=b, official=official,
                local_observed_prices_match=matches(a, official, "observed"),
                local_traded_prices_match=matches(a, official, "traded"),
                remote_observed_prices_match=matches(b, official, "observed"),
                remote_traded_prices_match=matches(b, official, "traded"),
                local_activity_matches=official is not None and all(a["activity"][k] == official[k] for k in ACTIVITY_FIELDS),
                remote_activity_matches=official is not None and all(b["activity"][k] == official[k] for k in ACTIVITY_FIELDS))


def audit(root, canonical_key, derived_key):
    store = HistoryStore(root, canonical_key, derived_key)
    results = []
    for label, requested_start, count, intervals in CASES:
        requested_end = requested_start + count*M
        start, end = aligned_window(requested_start, requested_end, intervals)
        local = store.query("1m", start_ms=start, end_ms=end, as_of_ms=end,
                            direction="forward", limit=5000)["rows"]
        remote, digest = api_rows("1m", start, end)
        result = dict(case=label, requested_start_ms=requested_start, requested_end_ms=requested_end,
                      start_ms=start, end_ms=end, minute_response_sha256=digest,
                      minutes=compare_rows(local, remote), intervals={})
        for tf in intervals:
            width = WIDTHS[tf]*M
            official, response_digest = api_rows(tf, start, end)
            by_time = {row["open_time_ms"]: row for row in official}
            result["intervals"][tf] = dict(response_sha256=response_digest,
                buckets=[inspect_bucket(t, t+width, local, remote, by_time.get(t))
                         for t in range(start, end, width)])
        results.append(result)
    checksums = []
    for month in ("2023-11", "2024-10", "2025-08"):
        name = f"BTCUSDT-1m-{month}.zip"
        local_digest = file_hash(root / "raw/klines/1m" / name)
        parts = fetch(ARCHIVE + name + ".CHECKSUM").decode("ascii").split()
        if len(parts) != 2 or parts[1] != name or len(parts[0]) != 64:
            raise ValueError("invalid published checksum")
        checksums.append(dict(file=name, local_sha256=local_digest,
                              published_sha256=parts[0].lower(), matches=local_digest == parts[0].lower()))
    return dict(canonical_fingerprint=canonical_key, derived_fingerprint=derived_key,
                source=ENDPOINT, archive_checksums=checksums, cases=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--canonical-fingerprint", required=True)
    parser.add_argument("--derived-fingerprint", required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.dataset_root, args.canonical_fingerprint, args.derived_fingerprint), indent=2))


if __name__ == "__main__":
    main()
