"""Causal full-history projection of concurrent structural cycles."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external_workspace import ExternalIndex, SeriesIndex, level_wire, event_wire, swing_wire
from research_poc.smc.nested_cycles import CycleStudy, VERSION

ENGINES = {"cycle-pw": "previous_wick", "cycle-minute-pw": "minute_pw"}


def scoped_level(tf, value, role, direction, scope, cycle_id, parent=None, qualified=None):
    w = level_wire(tf, value, role, direction, qualified)
    w.update(cycle_scope=scope, cycle_id=cycle_id, parent_cycle_id=parent)
    w["level_id"] = scope + ":" + w["level_id"]
    return w


class CycleSeries(SeriesIndex):
    def __init__(self, tf):
        super().__init__(tf)
        self.counts = Counter()
        self.max_age = Counter()
        self.last_break = {}
        self.max_break_interval = Counter()
        self.max_weak_delay = Counter()
        self.last_weak = {}
        self.parent_child_breaks = 0
        self.max_child_breaks_in_parent = 0
        self.last_parent = None

    def append_cycles(self, bar, swings, events, state):
        t = bar.available_at_ms
        if bar.timeframe != self.tf or (self.times and t <= self.times[-1]):
            raise ValueError("invalid cycle index order")
        if self.first_open is None:
            self.first_open = bar.open_ms
        levels, notes, labels = [], [], []
        for scope in ("external", "internal"):
            s = state[scope]
            d, cid = s["direction"], s["cycle_id"]
            parent = s.get("parent_cycle_id")
            labels.append(f"{scope}: {d or 'unresolved'} · {s['phase']}")
            self.counts[scope + "_phase_" + s["phase"]] += 1
            if s["started_at_ms"] is not None:
                self.max_age[scope] = max(self.max_age[scope], t - s["started_at_ms"])
            for role in ("strong", "weak"):
                if s[role]:
                    levels.append(scoped_level(self.tf, s[role], role, d, scope, cid, parent))
            if s["impulse"] is not None and s["weak"] is None:
                p = s["impulse"]
                levels.append(scoped_level(self.tf, p, "developing", d, scope, cid, parent,
                                           p["origin_ms"] + WIDTHS[self.tf]))
            notes.extend(f"{self.tf.upper()} {scope}: {n}" for n in s["diagnostics"])
            self.counts.update(scope + "_" + n for n in s["diagnostics"])
            if s["weak_evidence"] is not None:
                ev = s["weak_evidence"]
                notes.append(f"{self.tf.upper()} {scope} Weak: {ev['kind']} at {ev['qualified_at_ms']}; source {ev['source_minute_ms']}")
                if ev["child_event_id"]:
                    notes.append(f"{self.tf.upper()} correction child event: {ev['child_event_id']}")
                key = (cid, ev["qualified_at_ms"])
                if self.last_weak.get(scope) != key:
                    self.counts[scope + "_weak_" + ev["kind"]] += 1
                    self.max_weak_delay[scope] = max(self.max_weak_delay[scope], t - s["weak"]["origin_ms"])
                    self.last_weak[scope] = key
        self.times.append(t)
        compact = (" | ".join(labels), levels, notes)
        self.states.append(self.states[-1] if self.states and self.states[-1] == compact else compact)
        seen = set()
        for item in events:
            e, scope = item.event, item.scope
            if scope == "internal" and item.parent_cycle_id is not None:
                if item.parent_cycle_id != self.last_parent:
                    self.parent_child_breaks = 0
                    self.last_parent = item.parent_cycle_id
                self.parent_child_breaks += 1
                self.max_child_breaks_in_parent = max(self.max_child_breaks_in_parent, self.parent_child_breaks)
                if not any(x.scope == "external" for x in events):
                    self.counts["internal_break_without_external_break"] += 1
            if e.confirmed_at_ms != t or e.timeframe != self.tf or scope in seen:
                raise ValueError("invalid cycle event")
            seen.add(scope)
            w = event_wire(e)
            w.update(cycle_scope=scope, closed_cycle_id=item.closed_cycle_id,
                     next_cycle_id=item.next_cycle_id, parent_cycle_id=item.parent_cycle_id,
                     transition_reclaim=item.transition_reclaim,
                     reason=f"Nested {scope}: completed close through its own qualified boundary")
            w["promoted"] = scoped_level(self.tf, asdict(e.protection), "strong", e.direction,
                                         scope, item.next_cycle_id, item.parent_cycle_id)
            self.events.append(w)
            self.event_times.append(t)
            self.counts[scope + "_" + e.kind] += 1
            if scope in self.last_break:
                last_segment, last_at = self.last_break[scope]
                if last_segment == e.segment:
                    self.max_break_interval[scope] = max(self.max_break_interval[scope], t - last_at)
            self.last_break[scope] = (e.segment, t)
        for s in swings:
            if s.available_at_ms != t or s.timeframe != self.tf or (self.swing_sources and s.source_minute_ms <= self.swing_sources[-1]):
                raise ValueError("invalid cycle swing order")
            self.swings.append(swing_wire(s))
            self.swing_sources.append(s.source_minute_ms)

    def summary(self):
        return {"rows": len(self.times), **dict(self.counts),
                "max_cycle_age_hours": {s: self.max_age[s] / 3600000 for s in ("external", "internal")},
                "max_inter_break_hours": {s: self.max_break_interval[s] / 3600000 for s in ("external", "internal")},
                "max_weak_origin_delay_hours": {s: self.max_weak_delay[s] / 3600000 for s in ("external", "internal")},
                "max_child_breaks_in_parent_cycle": self.max_child_breaks_in_parent}


class CycleIndex(ExternalIndex):
    def __init__(self, view, engine_id, series):
        super().__init__(view, engine_id, series)
        self.fingerprint = sha256((self.fingerprint + f":cycles-v{VERSION}").encode()).hexdigest()

    def project(self, start, end, cutoff):
        result = super().project(start, end, cutoff)
        result["cycle_version"] = VERSION
        return result


def build(view, engine_id):
    from research_poc.smc.internal import bars_until
    from research_poc.smc.minute_pw import MinuteCursor
    from research_poc.smc.swing_review import minute_history
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    method, end = ENGINES[engine_id], view.store.cutoff
    series = {}
    for tf in WIDTHS:
        reader = MinuteCursor(minute_history(view, 0, end)).read if method == "minute_pw" else None
        study = CycleStudy(tf, method, reader)
        index = CycleSeries(tf)
        for bar in bars_until(view, tf, end):
            swings, events, state = study.update(bar)
            index.append_cycles(bar, swings, events, state)
        series[tf] = index
    return CycleIndex(view, engine_id, series)


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--method", choices=("pw", "minute-pw"), default="pw")
    a = p.parse_args()
    run = build(InspectionHistory(), "cycle-" + a.method)
    print(json.dumps({"engine_id": run.engine_id, **run.identity,
                      "timeframes": {tf: s.summary() for tf, s in run.series.items()},
                      "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
