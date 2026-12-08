"""Read-only attribution of long structural cycles, not a new detector."""
from collections import Counter
from datetime import datetime, timezone
from statistics import median

from research_poc.smc.nested_cycles import CycleStudy
from research_poc.smc.internal import bars_until
from research_poc.engine.contracts import WIDTHS

SCOPES = ("external", "internal")
HOUR = 3600000


def utc(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).isoformat() if t is not None else None


class CycleGap:
    def __init__(self, state):
        self.id = state["cycle_id"]
        self.start = self.end = state["started_at_ms"]
        self.direction = state["direction"]
        self.strong = state["strong"]
        self.weak = None
        self.weak_at = None
        self.counts = Counter()
        self.low = self.high = None
        self.previous_swing = None
        self.legs = []
        self.max_leg = None
        self.impulse = state["impulse"]

    def observe(self, bar, state, swings, events):
        # This observation belongs to the still-active cycle only.
        self.end = bar.available_at_ms
        self.low = bar.low_units if self.low is None else min(self.low, bar.low_units)
        self.high = bar.high_units if self.high is None else max(self.high, bar.high_units)
        self.impulse = state["impulse"]
        self.counts["closed_bars"] += 1
        self.counts["awaiting_weak" if state["weak"] is None else "waiting_on_boundaries"] += 1
        if state["weak"] is not None:
            self.weak = state["weak"]
            self.weak_at = self.weak["qualified_at_ms"]
        for item in events:
            self.counts["other_scope_" + item.event.kind] += 1
        for s in swings:
            if s.source_minute_ms < self.start:
                continue
            self.counts["base_turns"] += 1
            prev = self.previous_swing
            if prev is not None and prev.side != s.side:
                distance = abs(s.price_units - prev.price_units)
                self.legs.append(distance)
                if self.max_leg is None or distance > self.max_leg["distance_units"]:
                    self.max_leg = {"distance_units": distance, "from_ms": prev.source_minute_ms,
                                    "to_ms": s.source_minute_ms, "from_units": prev.price_units,
                                    "to_units": s.price_units}
            self.previous_swing = s

    def summary(self, end_reason, end_at):
        distance = abs(self.weak["price_units"] - self.strong["price_units"]) if self.weak else None
        return {"cycle_id": self.id, "direction": self.direction, "start_utc": utc(self.start),
                "last_unchanged_close_utc": utc(self.end), "end_utc": utc(end_at),
                "end_reason": end_reason, "age_hours": (self.end-self.start)/HOUR,
                "until_end_hours": (end_at-self.start)/HOUR,
                "strong_units": self.strong["price_units"],
                "weak_units": self.weak["price_units"] if self.weak else None,
                "weak_origin_utc": utc(self.weak["source_minute_ms"]) if self.weak else None,
                "weak_available_utc": utc(self.weak_at),
                "last_impulse_units": self.impulse["price_units"] if self.impulse else None,
                "observed_low_units": self.low, "observed_high_units": self.high,
                **dict(self.counts),
                "median_base_leg_units": median(self.legs) if self.legs else None,
                "largest_base_leg": self.max_leg,
                "largest_base_leg_fraction_of_boundary_width":
                    self.max_leg["distance_units"]/distance if distance and self.max_leg else None}


def audit(bars, timeframe, top=5):
    study = CycleStudy(timeframe)
    active = {s: None for s in SCOPES}
    longest = {s: [] for s in SCOPES}
    totals = {s: Counter() for s in SCOPES}

    def finish(scope, gap, why, at):
        if gap is None:
            return
        row = gap.summary(why, at)
        longest[scope].append(row)
        longest[scope].sort(key=lambda r: r["until_end_hours"], reverse=True)
        del longest[scope][top:]
        totals[scope]["cycles"] += 1
        totals[scope].update(gap.counts)
        totals[scope]["ended_" + why] += 1

    last = None
    for bar in bars:
        swings, events, state = study.update(bar)
        last = bar.available_at_ms
        for scope in SCOPES:
            current, gap = state[scope], active[scope]
            cid = current["cycle_id"]
            if gap is not None and gap.id != cid:
                own = next((e.event.kind for e in events if e.scope == scope), None)
                finish(scope, gap, own or "reset", last)
                active[scope] = gap = None
            if cid is None:
                totals[scope]["unresolved_bars"] += 1
                continue
            if gap is None:
                active[scope] = CycleGap(current)
                continue
            gap.observe(bar, current, swings, [e for e in events if e.scope != scope])
    if last is not None:
        for scope in SCOPES:
            finish(scope, active[scope], "cutoff", last)
    return {s: {"totals": dict(totals[s]), "longest_cycles": longest[s]} for s in SCOPES}


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=("4h", "15m", "both"), default="both")
    p.add_argument("--top", type=int, default=3)
    args = p.parse_args()
    if not 1 <= args.top <= 20:
        p.error("--top must be between 1 and 20")
    view = InspectionHistory()
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    frames = WIDTHS if args.timeframe == "both" else (args.timeframe,)
    report = {tf: audit(bars_until(view, tf, view.store.cutoff), tf, args.top) for tf in frames}
    print(json.dumps({"method": "previous_wick", "canonical_fingerprint": view.store.canonical_key,
                      "derived_fingerprint": view.store.derived_key,
                      "quality_fingerprint": view.quality_fingerprint,
                      "timeframes": report, "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
