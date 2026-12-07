"""Inspect alternating swing candidates without choosing a winner by event count."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.pullback import PullbackStudy
from research_poc.smc.relative_pullback import METHODS, RelativePullbackStudy
from research_poc.smc.swings import classify


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat()


class Measure:
    def __init__(self, detector):
        self.detector = detector
        self.counts = Counter()
        self.deferred = 0
        self.last_event = None
        self.last_prices = {}
        self.segment = None
        self.longest_delay = 0
        self.longest_silent = []
        self.gap_histogram = Counter()
        self.start = None
        self.last_at = None
        self.range_high = None
        self.range_low = None
        self.confirmations = 0

    def _finish(self, kind):
        if self.start is None or self.last_at is None or self.last_at <= self.start:
            return
        width = WIDTHS[self.detector.timeframe]
        slots = (self.last_at - self.start) // width
        entry = {"kind": kind, "start_utc": utc(self.start), "end_utc": utc(self.last_at),
                 "slots": slots, "hours": slots * width / 3600000,
                 "high_units": self.range_high, "low_units": self.range_low}
        self.longest_silent.append(entry)
        self.longest_silent.sort(key=lambda e: e["slots"], reverse=True)
        del self.longest_silent[10:]
        if kind == "between_confirmations":
            self.gap_histogram[slots] += 1

    def _new_interval(self, start):
        self.start = start
        self.last_at = start
        self.range_high = None
        self.range_low = None

    def step(self, bar, seen):
        d = self.detector
        events = d.update(bar)
        s = d.snapshot()
        self.deferred += int(s["deferred"])
        usable = bar.complete and bar.trade_count > 0
        if not usable or s["segment"] != self.segment:
            self._finish("segment_end" if self.confirmations else "unresolved_segment")
            self.start = self.last_at = None
            self.last_event = None
            self.last_prices = {}
            self.confirmations = 0
            self.segment = s["segment"]
            if usable:
                self._new_interval(bar.open_ms)
        if not usable:
            if events:
                raise ValueError("event on unusable candle")
            return
        self.last_at = bar.available_at_ms
        self.range_high = bar.high_units if self.range_high is None else max(self.range_high, bar.high_units)
        self.range_low = bar.low_units if self.range_low is None else min(self.range_low, bar.low_units)
        if len(events) > 1:
            raise ValueError("multiple finalized swings in one candle")
        for e in events:
            origin = seen[e.origin_ms]
            reference = seen[getattr(e, "reference_open_ms", e.origin_ms)]
            if (e.timeframe != bar.timeframe or e.method != d.method or e.segment != s["segment"]
                    or e.origin_ms >= bar.open_ms or e.available_at_ms != bar.available_at_ms
                    or e.trigger_open_ms != bar.open_ms or e.price_units != getattr(origin, e.side + "_units")
                    or e.source_minute_ms != getattr(origin, e.side + "_source_ms")
                    or e.classification != classify(e.side, e.price_units, self.last_prices.get(e.side))):
                raise ValueError("invalid event provenance or classification")
            high = e.side == "high"
            target = reference.low_units if high else reference.high_units
            observed = bar.close_units if d.method == "previous_close" else bar.low_units if high else bar.high_units
            if e.pullback_price_units != target or not (observed < target if high else observed > target):
                raise ValueError("invalid confirmation evidence")
            if d.method in METHODS and reference.available_at_ms != bar.open_ms:
                raise ValueError("reference is not previous completed candle")
            prev = self.last_event
            if prev is not None and (prev.side == e.side or prev.origin_ms >= e.origin_ms
                    or prev.available_at_ms >= e.available_at_ms
                    or (prev.price_units <= e.price_units if prev.side == "high" else prev.price_units >= e.price_units)):
                raise ValueError("invalid alternating leg")
            self._finish("between_confirmations" if self.confirmations else "startup")
            self._new_interval(bar.available_at_ms)
            self.confirmations += 1
            self.last_event = e
            self.last_prices[e.side] = e.price_units
            self.counts[e.classification] += 1
            self.longest_delay = max(self.longest_delay, e.available_at_ms - e.origin_ms)

    def result(self):
        self._finish("tail" if self.confirmations else "unresolved_tail")
        return {"events": sum(self.counts.values()), "classifications": dict(self.counts),
                "outside_deferrals": self.deferred, "max_origin_to_availability_hours": self.longest_delay / 3600000,
                "inter_confirmation_slots_histogram": dict(sorted(self.gap_histogram.items())),
                "longest_silent_intervals": self.longest_silent}


def evaluate(bars, tf):
    measures = [Measure(PullbackStudy(tf)), *(Measure(RelativePullbackStudy(tf, m)) for m in METHODS)]
    seen = {}
    valid = 0
    for bar in bars:
        if bar.timeframe != tf or bar.open_ms in seen:
            raise ValueError("unexpected candle")
        seen[bar.open_ms] = bar
        valid += int(bar.complete and bar.trade_count > 0)
        for m in measures:
            m.step(bar, seen)
    return {"rows": len(seen), "usable_rows": valid, "invariants_pass": True,
            "methods": {m.detector.method: m.result() for m in measures}}


def history(view, tf):
    cursor = None
    while True:
        page = view.store.query(tf, start_ms=0, end_ms=view.store.cutoff, as_of_ms=view.store.cutoff,
                                direction="forward", limit=5000, cursor_ms=cursor, include_incomplete=True)
        for row in page["rows"]:
            bar = CompletedCandle.from_row(tf, row)
            if bar.available_at_ms > view.store.cutoff:
                raise ValueError("future candle")
            yield bar
        if not page["has_more"]:
            return
        nxt = page["next_cursor_ms"]
        if nxt is None or (cursor is not None and nxt <= cursor):
            raise ValueError("invalid cursor")
        cursor = nxt


def main():
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=("15m", "4h", "both"), default="both")
    a = p.parse_args()
    view = InspectionHistory()
    intervals = tuple(WIDTHS) if a.timeframe == "both" else (a.timeframe,)
    print(json.dumps({"canonical_fingerprint": view.store.canonical_key,
                      "derived_fingerprint": view.store.derived_key, "status": view.status,
                      "timeframes": {tf: evaluate(history(view, tf), tf) for tf in intervals},
                      "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
