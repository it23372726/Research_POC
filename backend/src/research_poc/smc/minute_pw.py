"""Experimental PW with conservative minute-ordered outside-bar turns."""
from collections import Counter
from dataclasses import asdict, dataclass

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.relative_pullback import RelativePullbackStudy, RelativeSwing
from research_poc.smc.swing_review import Probe, first_crossings, key
from research_poc.smc.swings import classify

METHOD = "minute_pw"


@dataclass(frozen=True, slots=True)
class MinuteSwing(RelativeSwing):
    evidence: str
    crossing_minute_ms: int | None


def separated_crossings(probe, minutes):
    result = first_crossings(probe, minutes)
    if result["order"] not in ("upper_first", "lower_first"):
        return result["order"], None, None
    upper = [r["open_time_ms"] for r in minutes if r["trade_count"] > 0 and r["high_price_units"] > probe.upper]
    lower = [r["open_time_ms"] for r in minutes if r["trade_count"] > 0 and r["low_price_units"] < probe.lower]
    if upper[-1] < lower[0]:
        return "upper_then_lower", upper[0], lower[0]
    if lower[-1] < upper[0]:
        return "lower_then_upper", upper[0], lower[0]
    return "interleaved", None, None


class MinutePW(RelativePullbackStudy):
    """Only override active outside bars with separated traded-minute crossings.

    Ordinary bars and unresolved cases follow baseline PW. All events become
    available at the parent close, including two ordered turns in one bar.
    The inherited method remains previous_wick for ordinary update semantics.
    """
    def __init__(self, timeframe):
        super().__init__(timeframe, "previous_wick")
        self.last_resolution = "ordinary"

    def probe(self, bar):
        if (bar.timeframe != self.timeframe or self.last is None or
                bar.open_ms != self.last + WIDTHS[self.timeframe] or
                not bar.complete or not bar.trade_count or self.anchor is None):
            return None
        a, p = self.anchor, self.previous
        upper = a.high_units if self.side == "high" else p.high_units
        lower = a.low_units if self.side == "low" else p.low_units
        if bar.high_units > upper and bar.low_units < lower:
            return Probe(bar, self.side, upper, lower)
        return None

    def _final(self, side, origin, trigger, level, reference, crossing, evidence):
        price = getattr(origin, side + "_units")
        event = MinuteSwing(self.timeframe, METHOD, self.segment, 1, side, price,
                            origin.open_ms, getattr(origin, side + "_source_ms"),
                            trigger.available_at_ms, classify(side, price, self.final_prices.get(side)),
                            level, trigger.open_ms, reference.open_ms, evidence, crossing)
        self.final_prices[side] = price
        return event

    def update(self, bar, read_minutes=None):
        self.last_resolution = "ordinary"
        probe = self.probe(bar)
        if probe is not None and read_minutes is not None:
            order, upper_at, lower_at = separated_crossings(probe, list(read_minutes(bar.open_ms, bar.available_at_ms)))
            self.last_resolution = order
            if order in ("upper_then_lower", "lower_then_upper"):
                side = self.side
                high = side == "high"
                other = "low" if high else "high"
                a, p = self.anchor, self.previous
                reversal = lower_at if high else upper_at
                extension = upper_at if high else lower_at
                reverse_level = probe.lower if high else probe.upper
                extension_level = probe.upper if high else probe.lower
                if extension < reversal:
                    # The new extreme occurs before all opposing penetrations.
                    events = (self._final(side, bar, bar, reverse_level, p, reversal, order),)
                    self.side = other
                else:
                    # Previous leg turns, then the original extreme is exceeded.
                    q = self.lows if high else self.highs
                    opposite = bar
                    if q:
                        old = q[0]
                        if (old.low_units <= bar.low_units if high else old.high_units >= bar.high_units):
                            opposite = old
                    events = (self._final(side, a, bar, reverse_level, p, reversal, order),
                              self._final(other, opposite, bar, extension_level, a, extension, order))
                self.anchor = self.previous = self.reference = bar
                self.last = bar.open_ms
                self.highs.clear()
                self.lows.clear()
                self.deferred = False
                return events
        elif probe is not None:
            self.last_resolution = "no_minute_evidence"
        return tuple(MinuteSwing(**{**asdict(e), "method": METHOD}, evidence="ordinary_pw",
                                 crossing_minute_ms=None) for e in super().update(bar))


class MinuteCursor:
    """Sequential read of sorted canonical minutes; no random per-bar queries."""
    def __init__(self, rows):
        self.rows = iter(rows)
        self.previous = None
        self.current = self._next()
        self.end = 0

    def _next(self):
        row = next(self.rows, None)
        if row is not None:
            t = row["open_time_ms"]
            if (self.previous is not None and t <= self.previous) or row["available_at_ms"] != t + 60000:
                raise ValueError("invalid canonical minute order or availability")
            self.previous = t
        return row

    def read(self, start, end):
        if start < self.end or end <= start:
            raise ValueError("minute windows must be chronological and disjoint")
        self.end = end
        result = []
        while self.current is not None and self.current["open_time_ms"] < end:
            if self.current["open_time_ms"] >= start:
                result.append(self.current)
            self.current = self._next()
        return result


def evaluate(bars, tf, reader):
    baseline, candidate = RelativePullbackStudy(tf), MinutePW(tf)
    old, new, seen = {}, {}, {}
    counts = Counter()
    last = None
    for b in bars:
        if b.open_ms in seen:
            raise ValueError("duplicate parent candle")
        seen[b.open_ms] = b
        for e in baseline.update(b):
            old[key(e)] = e
        events = candidate.update(b, reader)
        counts[candidate.last_resolution] += 1
        for e in events:
            origin = seen[e.origin_ms]
            if (e.available_at_ms != b.available_at_ms or e.trigger_open_ms != b.open_ms or
                    e.price_units != getattr(origin, e.side + "_units") or
                    e.source_minute_ms != getattr(origin, e.side + "_source_ms") or
                    e.source_minute_ms >= e.available_at_ms or key(e) in new):
                raise ValueError("invalid minute-informed swing provenance")
            if e.crossing_minute_ms is not None and not (e.source_minute_ms < e.crossing_minute_ms < e.available_at_ms):
                raise ValueError("invalid ordered crossing")
            if last is not None and e.segment == last.segment:
                if (last.side == e.side or last.source_minute_ms >= e.source_minute_ms or
                        last.available_at_ms > e.available_at_ms or
                        (last.price_units <= e.price_units if last.side == "high" else last.price_units >= e.price_units)):
                    raise ValueError("invalid minute-informed alternating leg")
            last = e
            new[key(e)] = e
    shared = old.keys() & new.keys()
    def examples(a, b):
        return [asdict(a[k]) for k in sorted(a.keys() - b.keys(), key=lambda k: (k[1], k[2], k[0]))[:10]]
    return {"rows": len(seen), "baseline_events": len(old), "minute_pw_events": len(new),
            "shared_geometry": len(shared), "baseline_only": len(old)-len(shared),
            "minute_only": len(new)-len(shared), "resolution_counts": dict(counts),
            "baseline_only_examples": examples(old, new), "minute_only_examples": examples(new, old),
            "invariants_pass": True}


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    from research_poc.smc.swing_audit import history
    from research_poc.smc.swing_review import minute_history
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=("15m", "4h", "both"), default="both")
    a = p.parse_args()
    view = InspectionHistory()
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    reports = {}
    for tf in (tuple(WIDTHS) if a.timeframe == "both" else (a.timeframe,)):
        cursor = MinuteCursor(minute_history(view, 0, view.store.cutoff))
        reports[tf] = evaluate(history(view, tf), tf, cursor.read)
    print(json.dumps({"canonical_fingerprint": view.store.canonical_key,
                      "derived_fingerprint": view.store.derived_key, "status": view.status,
                      "timeframes": reports, "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
