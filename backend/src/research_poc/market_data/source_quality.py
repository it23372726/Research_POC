"""Audit every contiguous zero-trade run against fresh direct REST responses.

Evidence only: never replace source candles, and never equate agreement on
these windows with verification of the rest of the history.
"""
import hashlib
import json
from pathlib import Path

from research_poc.core.candles import MINUTE_MS as M
from research_poc.market_data.source_crosscheck import FIELDS, api_rows, inspect_bucket
from research_poc.market_data.validation import MINUTES
from research_poc.storage.canonical import ParquetCodec
from research_poc.storage.derived import parent_candles, parent_manifest


def ranges(times):
    result = []
    for t in sorted(set(times)):
        if result and result[-1]["end_ms"] == t:
            result[-1]["end_ms"] += M
            result[-1]["minutes"] += 1
        else:
            result.append({"start_ms": t, "end_ms": t+M, "minutes": 1})
    return result


def compare(local, remote):
    a, b = ({r["open_time_ms"]: r for r in rows} for rows in (local, remote))
    if len(a) != len(local) or len(b) != len(remote):
        raise ValueError("duplicate source comparison timestamp")
    differences = []
    for t in sorted(a.keys() | b.keys()):
        if t not in a or t not in b or any(a[t][k] != b[t][k] for k in FIELDS):
            differences.append({"open_time_ms": t,
                                "local": {k: a[t][k] for k in FIELDS} if t in a else None,
                                "remote": {k: b[t][k] for k in FIELDS} if t in b else None})
    return differences


def candidate_window(start, end, local, remote, official_by_tf):
    """Compare complete 1m reconstructions to independently requested 15m/4h."""
    cases = {}
    for tf in ("15m", "4h"):
        width = MINUTES[tf] * M
        official = {r["open_time_ms"]: r for r in official_by_tf[tf]}
        cases[tf] = [inspect_bucket(t, t+width, local, remote, official.get(t))
                     for t in range(start, end, width)]
    def consistent(side):
        rows = local if side == "local" else remote
        if [r["open_time_ms"] for r in rows] != list(range(start, end, M)):
            return False
        for buckets in cases.values():
            for b in buckets:
                count = b[f"{side}_minutes"]["active_minutes"]
                geometry = f"{side}_traded_prices_match" if count else f"{side}_observed_prices_match"
                if b[geometry] is not True or not b[f"{side}_activity_matches"]:
                    return False
        return True
    a, b = consistent("local"), consistent("remote")
    return {"local_consistent": a, "remote_consistent": b,
            "classification": "both_consistent" if a and b else
                              "local_only_consistent" if a else
                              "remote_only_consistent" if b else "neither_consistent",
            "comparisons": cases}


def audit_all_runs(store, *, fetch=api_rows):
    manifest = parent_manifest(store.canonical_dir, store.canonical_key)
    audit = manifest["identity"]["audit"]
    zero_times = [c.open_time_ms for c in parent_candles(store.canonical_dir, manifest, ParquetCodec())
                  if c.trade_count == 0]
    results = []
    disagreement_times, unverified = [], []
    for run in ranges(zero_times):
        start = max(audit["first_ms"], run["start_ms"]-M)
        end = min(store.cutoff, run["end_ms"]+M)
        local = store.query("1m", start_ms=start, end_ms=end, as_of_ms=end,
                            direction="forward", limit=5000)["rows"]
        if end-start > 1500*M:
            raise ValueError("zero-trade run requires paginated direct retrieval")
        result = {**run, "request_start_ms": start, "request_end_ms": end}
        try:
            remote, digest = fetch("1m", start, end)
            differences = compare(local, remote)
            result.update(status="different" if differences else "identical",
                          response_sha256=digest, compared_local_rows=len(local),
                          compared_remote_rows=len(remote), differences=differences,
                          remote_zero_trade_minutes=sum(r["trade_count"] == 0 for r in remote
                              if run["start_ms"] <= r["open_time_ms"] < run["end_ms"]))
            disagreement_times.extend(d["open_time_ms"] for d in differences)
        except Exception as exc:
            # Explicitly retain the failed scope; a failed request is not agreement.
            result.update(status="request_failed", error=f"{type(exc).__name__}: {exc}")
            unverified.append({"start_ms": start, "end_ms": end})
        results.append(result)
    # Retain the broader known disputed source windows, even if a later minute
    # response agrees. October higher-timeframe responses were contradictory.
    known = [
        {"start_ms": 1699632000000, "end_ms": 1699646400000,
         "reason": "2023-11-10 archive versus REST discrepancy"},
        {"start_ms": 1730145600000, "end_ms": 1730160000000,
         "reason": "2024-10-28 archive versus REST and cross-timeframe discrepancies"},
    ] if store.canonical_key == "4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265" else []
    # Recheck every disputed 4h window at three resolutions, without treating
    # a consistent REST reconstruction as authorization to patch canonical data.
    width = 240*M
    starts = {t//width*width for t in disagreement_times}
    for window in known:
        starts.update(range(window["start_ms"]//width*width, window["end_ms"], width))
    candidates = []
    for start in sorted(starts):
        end = start + width
        item = {"start_ms": start, "end_ms": end}
        if start < audit["first_ms"] or end > store.cutoff:
            item["classification"] = "outside_complete_coverage"
        else:
            local = store.query("1m", start_ms=start, end_ms=end, as_of_ms=end,
                                direction="forward", limit=5000)["rows"]
            try:
                remote, digest = fetch("1m", start, end)
                official, hashes = {}, {"1m": digest}
                for tf in ("15m", "4h"):
                    official[tf], hashes[tf] = fetch(tf, start, end)
                item.update(candidate_window(start, end, local, remote, official),
                            response_hashes=hashes)
            except Exception as exc:
                item.update(classification="request_failed", error=f"{type(exc).__name__}: {exc}")
        candidates.append(item)
    return {"canonical_fingerprint": store.canonical_key, "zero_trade_minutes": len(zero_times),
            "runs": len(results), "identical_runs": sum(r["status"] == "identical" for r in results),
            "different_runs": sum(r["status"] == "different" for r in results),
            "failed_runs": sum(r["status"] == "request_failed" for r in results),
            "disagreement_minutes": len(set(disagreement_times)),
            "disagreement_ranges": ranges(disagreement_times), "unverified_ranges": unverified,
            "known_disputed_windows": known, "details": results,
            "candidate_windows": candidates,
            "candidate_classifications": {k: sum(c["classification"] == k for c in candidates)
                                          for k in sorted({c["classification"] for c in candidates})},
            "scope": "all observed zero-trade runs plus one surrounding minute on each side; not whole-history external verification"}


def quality_digest(report):
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def query_quality(row, quality):
    """Retrospective quality classification, not a historical trading feature."""
    start, end = row["open_time_ms"], row["close_time_ms"]+1
    if any(start < r["end_ms"] and end > r["start_ms"] for r in
           quality["disagreement_ranges"] + quality["known_disputed_windows"]):
        return "source_disagreement"
    if any(start < r["end_ms"] and end > r["start_ms"] for r in quality["unverified_ranges"]):
        return "unverified_source_window"
    return "not_flagged"
