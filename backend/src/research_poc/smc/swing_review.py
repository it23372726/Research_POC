"""Read-only PW/PC comparison and minute-level outside-bar evidence audit."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.relative_pullback import RelativePullbackStudy

MINUTE = 60000


@dataclass(frozen=True, slots=True)
class Probe:
    bar: CompletedCandle
    side: str | None
    upper: int
    lower: int


def key(event):
    return event.side, event.origin_ms, event.source_minute_ms, event.price_units


def compare(bars, timeframe):
    pw = RelativePullbackStudy(timeframe, "previous_wick")
    pc = RelativePullbackStudy(timeframe, "previous_close")
    w, c, probes = {}, {}, []
    rows = 0
    previous = None
    for bar in bars:
        rows += 1
        before = pw.snapshot()
        for detector, events in ((pw, w), (pc, c)):
            for event in detector.update(bar):
                k = key(event)
                if k in events:
                    raise ValueError("duplicate swing identity")
                events[k] = event
        if pw.snapshot()["deferred"]:
            if previous is None or previous.available_at_ms != bar.open_ms:
                raise ValueError("outside observation without prior candle")
            side = before["side"]
            upper = before["price_units"] if side == "high" else previous.high_units
            lower = before["price_units"] if side == "low" else previous.low_units
            if lower > upper or not (bar.high_units > upper and bar.low_units < lower):
                raise ValueError("inconsistent outside deferral evidence")
            probes.append(Probe(bar, side, upper, lower))
        previous = bar
    common = w.keys() & c.keys()
    delays = Counter("pw_earlier" if w[k].available_at_ms < c[k].available_at_ms else
                     "pc_earlier" if w[k].available_at_ms > c[k].available_at_ms else "same" for k in common)
    def examples(a, b):
        return [{"side": k[0], "origin_ms": k[1], "source_minute_ms": k[2],
                 "price_units": k[3], "available_at_ms": a[k].available_at_ms}
                for k in sorted(a.keys() - b.keys(), key=lambda k: (k[1], k[0]))[:10]]
    return {"rows": rows, "pw": len(w), "pc": len(c), "exact_shared": len(common),
            "pw_only": len(w.keys() - c.keys()), "pc_only": len(c.keys() - w.keys()),
            "pc_subset_of_pw": c.keys() <= w.keys(), "shared_availability": dict(delays),
            "pc_only_examples": examples(c, w), "pw_only_examples": examples(w, c),
            "outside_deferrals": len(probes), "startup_deferrals": sum(p.side is None for p in probes)}, probes


def first_crossings(probe, minutes):
    """Require complete minute coverage and exact V2 trade-price reconciliation."""
    bar = probe.bar
    expected = range(bar.open_ms, bar.available_at_ms, MINUTE)
    if [r["open_time_ms"] for r in minutes] != list(expected):
        return {"order": "incomplete_minutes"}
    active = [r for r in minutes if r["trade_count"] > 0]
    if not active:
        return {"order": "source_mismatch"}
    high = max(active, key=lambda r: r["high_price_units"])
    low = min(active, key=lambda r: r["low_price_units"])
    if (high["high_price_units"], low["low_price_units"], active[0]["open_price_units"],
            active[-1]["close_price_units"], high["open_time_ms"], low["open_time_ms"],
            sum(r["trade_count"] for r in minutes)) != (
            bar.high_units, bar.low_units, bar.open_units, bar.close_units,
            bar.high_source_ms, bar.low_source_ms, bar.trade_count):
        return {"order": "source_mismatch"}
    u = next((r["open_time_ms"] for r in active if r["high_price_units"] > probe.upper), None)
    l = next((r["open_time_ms"] for r in active if r["low_price_units"] < probe.lower), None)
    if u is None or l is None:
        return {"order": "source_mismatch"}
    return {"order": "upper_first" if u < l else "lower_first" if l < u else "same_minute",
            "upper_cross_ms": u, "lower_cross_ms": l}


def review_minutes(probes, minutes):
    """One chronological minute scan, bounded buffers for overlapping TF probes."""
    pending = iter(sorted(probes, key=lambda p: (p.bar.open_ms, p.bar.timeframe)))
    nxt = next(pending, None)
    active = []
    counts = {tf: Counter() for tf in WIDTHS}
    examples = {tf: {} for tf in WIDTHS}

    def finish(p, rows):
        result = first_crossings(p, rows)
        order = result["order"]
        if order in ("upper_first", "lower_first"):
            if p.side is None:
                category = "startup_" + order
            else:
                extension_first = (p.side == "high") == (order == "upper_first")
                category = "extension_first" if extension_first else "reversal_first"
        else:
            category = order
        tf = p.bar.timeframe
        counts[tf][category] += 1
        group = examples[tf].setdefault(category, [])
        if len(group) < 5:
            group.append({"open_ms": p.bar.open_ms, "available_at_ms": p.bar.available_at_ms,
                          "active_side": p.side, "upper": p.upper, "lower": p.lower, **result})

    previous = None
    for row in minutes:
        t = row["open_time_ms"]
        if previous is not None and t <= previous:
            raise ValueError("unordered canonical minutes")
        if row["available_at_ms"] != t + MINUTE:
            raise ValueError("invalid minute availability")
        previous = t
        while nxt is not None and nxt.bar.open_ms <= t:
            active.append((nxt, []))
            nxt = next(pending, None)
        remaining = []
        for p, rows in active:
            if t >= p.bar.available_at_ms:
                finish(p, rows)
            else:
                rows.append(row)
                remaining.append((p, rows))
        active = remaining
        if nxt is None and not active:
            break
    for p, rows in active:
        finish(p, rows)
    while nxt is not None:
        finish(nxt, [])
        nxt = next(pending, None)
    return {tf: {"counts": dict(counts[tf]), "examples": examples[tf]} for tf in WIDTHS}


def minute_history(view, start, end):
    cursor = None
    while True:
        page = view.store.query("1m", start_ms=start, end_ms=end, as_of_ms=end,
                                direction="forward", limit=5000, cursor_ms=cursor)
        yield from page["rows"]
        if not page["has_more"]:
            return
        nxt = page["next_cursor_ms"]
        if nxt is None or (cursor is not None and nxt <= cursor):
            raise ValueError("invalid canonical page cursor")
        cursor = nxt


def main():
    from research_poc.storage.configured import InspectionHistory
    from research_poc.smc.swing_audit import history
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=("15m", "4h", "both"), default="both")
    p.add_argument("--comparison-only", action="store_true")
    a = p.parse_args()
    view = InspectionHistory()
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    summaries, probes = {}, []
    for tf in (tuple(WIDTHS) if a.timeframe == "both" else (a.timeframe,)):
        summaries[tf], found = compare(history(view, tf), tf)
        probes.extend(found)
    minute_review = None
    if not a.comparison_only:
        start = min((p.bar.open_ms for p in probes), default=0)
        end = max((p.bar.available_at_ms for p in probes), default=0)
        minute_review = review_minutes(probes, minute_history(view, start, end) if probes else ())
        for tf, summary in summaries.items():
            if sum(minute_review[tf]["counts"].values()) != summary["outside_deferrals"]:
                raise ValueError("unaccounted outside probes")
    print(json.dumps({"canonical_fingerprint": view.store.canonical_key,
                      "derived_fingerprint": view.store.derived_key, "status": view.status,
                      "comparisons": summaries, "minute_review": minute_review,
                      "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
