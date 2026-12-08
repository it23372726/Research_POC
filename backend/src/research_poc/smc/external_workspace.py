"""Read-only, indexed external candidate projection for the main chart.

Build each method once per selected inspection session, not per replay frame.
The full-history index is private to the backend; projection is as-of bounded.
"""
from bisect import bisect_left, bisect_right
from hashlib import sha256
import json

from research_poc.engine.contracts import WIDTHS

VERSION = 1
ENGINE_METHODS = {"external-pw": "previous_wick", "external-minute-pw": "minute_pw"}


def level_wire(tf, point, role, direction, qualified=None):
    at = point["qualified_at_ms"] if qualified is None else qualified
    name = role.capitalize() + " " + point["side"].capitalize()
    return {
        "level_id": f"{tf}:{role}:{point['source_minute_ms']}:{at}",
        "timeframe": tf, "role": name, "price_units": str(point["price_units"]),
        "origin_ms": point["origin_ms"], "source_minute_ms": point["source_minute_ms"],
        "qualified_at_ms": at, "provenance": f"external_{role}_{direction}",
    }


def event_wire(e):
    from dataclasses import asdict
    return {
        "event_id": e.event_id, "kind": e.kind, "timeframe": e.timeframe,
        "direction": "above" if e.direction == "bullish" else "below",
        "level_price_units": str(e.level.price_units), "origin_ms": e.level.origin_ms,
        "source_minute_ms": e.level.source_minute_ms, "qualified_at_ms": e.level.qualified_at_ms,
        "confirmed_at_ms": e.confirmed_at_ms, "trigger_open_ms": e.trigger_open_ms,
        "reason": "External candidate v1: completed close through " +
                  ("protected boundary" if e.kind == "CHoCH" else "qualified reference"),
        "provenance": "external_swing",
        "promoted": level_wire(e.timeframe, asdict(e.protection), "strong", e.direction),
    }


def swing_wire(s):
    return {"timeframe": s.timeframe, "kind": "pivot", "role": "candidate",
            "side": 1 if s.side == "high" else -1,
            "label": s.timeframe.upper() + " " + s.classification,
            "origin_ms": s.origin_ms, "source_minute_ms": s.source_minute_ms,
            "available_at_ms": s.available_at_ms, "price_units": str(s.price_units),
            "provenance": "external_raw", "end_ms": None}


class SeriesIndex:
    def __init__(self, tf):
        self.tf = tf
        self.times = []
        self.states = []
        self.events = []
        self.event_times = []
        self.swings = []
        self.swing_sources = []
        self.first_open = None

    def append(self, bar, swings, events, state):
        t = bar.available_at_ms
        if bar.timeframe != self.tf or (self.times and t <= self.times[-1]):
            raise ValueError("invalid external index order")
        if self.first_open is None:
            self.first_open = bar.open_ms
        direction = state["direction"]
        levels = []
        for role in ("strong", "weak"):
            if state[role] is not None:
                levels.append(level_wire(self.tf, state[role], role, direction))
        if state["impulse"] is not None and state["weak"] is None:
            p = state["impulse"]
            levels.append(level_wire(self.tf, p, "developing", direction,
                                     p["origin_ms"] + WIDTHS[self.tf]))
        notes = [self.tf.upper() + " " + note for note in state["diagnostics"]]
        if state["weak_evidence"]:
            ev = state["weak_evidence"]
            notes.append(self.tf.upper() + " Weak qualified through " +
                         str(ev["reference"]["price_units"]) + " price units")
        compact = (f"{direction or 'unresolved'} · {state['phase']}", levels, notes)
        self.times.append(t)
        self.states.append(self.states[-1] if self.states and self.states[-1] == compact else compact)
        for e in events:
            if e.confirmed_at_ms != t or e.timeframe != self.tf or (self.event_times and t <= self.event_times[-1]):
                raise ValueError("invalid external index event")
            self.events.append(event_wire(e))
            self.event_times.append(t)
        for s in swings:
            if s.available_at_ms != t or s.timeframe != self.tf or (self.swing_sources and s.source_minute_ms <= self.swing_sources[-1]):
                raise ValueError("invalid external index swing")
            self.swings.append(swing_wire(s))
            self.swing_sources.append(s.source_minute_ms)

    def state_at(self, cutoff):
        i = bisect_right(self.times, cutoff) - 1
        if i < 0:
            return None, "unresolved", [], []
        label, levels, notes = self.states[i]
        return self.times[i], label, levels, notes

    def project(self, start, end, cutoff):
        # Confirmation is an exclusive parent boundary. The event belongs to
        # its trigger candle; include triggers overlapping the requested window.
        width = WIDTHS[self.tf]
        lo = bisect_right(self.event_times, start)
        hi = min(bisect_left(self.event_times, end + width), bisect_right(self.event_times, cutoff))
        events = self.events[lo:hi]
        a, b = bisect_left(self.swing_sources, start), bisect_left(self.swing_sources, end)
        swings = [s for s in self.swings[a:b] if s["available_at_ms"] <= cutoff]
        return events, swings


class ExternalIndex:
    def __init__(self, view, engine_id, series):
        self.engine_id = engine_id
        self.series = series
        store = view.store
        starts = [s.first_open for s in series.values() if s.first_open is not None]
        if not starts:
            raise ValueError("no external observations")
        self.start = min(starts)
        self.end = store.cutoff
        self.identity = {"canonical_fingerprint": store.canonical_key,
                         "derived_fingerprint": store.derived_key,
                         "quality_fingerprint": view.quality_fingerprint}
        # Identity of deterministic inputs and algorithm version, not an
        # independent audit hash of all output records.
        self.fingerprint = sha256(json.dumps({**self.identity, "engine": engine_id,
            "version": VERSION, "start": self.start, "end": self.end},
            sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def project(self, start, end, cutoff):
        in_range = self.start <= cutoff <= self.end
        snapshot = None
        events, swings = [], []
        if in_range:
            states = {tf: s.state_at(cutoff) for tf, s in self.series.items()}
            available = [v[0] for v in states.values() if v[0] is not None]
            if available:
                snapshot = {"at_ms": max(available), "decision_state": states["15m"][1],
                            "context_state": states["4h"][1],
                            "levels": [l for v in states.values() for l in v[2]],
                            "diagnostics": [n for v in states.values() for n in v[3]]}
            for series in self.series.values():
                e, s = series.project(start, end, cutoff)
                events.extend(e)
                swings.extend(s)
        return {**self.identity, "available": True, "in_range": in_range,
                "diagnostic_only": False, "research_accepted": False,
                "reference_parity_verified": False, "external_version": VERSION,
                "engine_id": self.engine_id, "run_fingerprint": self.fingerprint,
                "start_ms": self.start, "end_ms": self.end, "as_of_ms": cutoff,
                "snapshot": snapshot,
                "events": sorted(events, key=lambda e: (e["confirmed_at_ms"], e["timeframe"])),
                "external_swings": sorted(swings, key=lambda s: (s["origin_ms"], s["timeframe"], s["source_minute_ms"]))}


def build(view, engine_id):
    from research_poc.smc.external_study import ExternalStudy
    from research_poc.smc.internal import bars_until
    from research_poc.smc.minute_pw import MinuteCursor
    from research_poc.smc.swing_review import minute_history
    method = ENGINE_METHODS[engine_id]
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    end = view.store.cutoff
    series = {}
    for tf in WIDTHS:
        reader = MinuteCursor(minute_history(view, 0, end)).read if method == "minute_pw" else None
        engine = ExternalStudy(tf, method, reader)
        index = SeriesIndex(tf)
        for bar in bars_until(view, tf, end):
            swings, events, state = engine.update(bar)
            index.append(bar, swings, events, state)
        series[tf] = index
    return ExternalIndex(view, engine_id, series)
