"""Experimental concurrent structural cycles. Rank is evidence, not ownership."""
from collections import deque
from dataclasses import asdict, dataclass, replace

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import Break, Level, Point, beyond, better, opposite, point
from research_poc.smc.relative_pullback import RelativePullbackStudy
from research_poc.smc.minute_pw import MinutePW

VERSION = 1
METHODS = ("previous_wick", "minute_pw")


@dataclass(frozen=True, slots=True)
class CycleEvent:
    event: Break
    scope: str
    closed_cycle_id: str | None
    next_cycle_id: str
    parent_cycle_id: str | None
    transition_reclaim: bool


def geometry(p):
    return Point(p.side, p.price_units, p.origin_ms, p.source_minute_ms)


def ordered_opposite(target, p):
    return (p.source_minute_ms > target.source_minute_ms and p.side != target.side
            and (p.price_units < target.price_units if target.side == "high"
                 else p.price_units > target.price_units))


class Cycle:
    """One immutable-boundary lifecycle; independent of other cycles."""
    def __init__(self, timeframe, method, scope):
        self.timeframe, self.method, self.scope = timeframe, method, scope
        self.reset()

    def reset(self):
        self.direction = None
        self.phase = "unresolved"
        self.cycle_id = None
        self.started_at = self.start_open = self.last_kind = None
        self.strong = self.weak = self.impulse = self.pullback = self.correction = None
        self.bootstrap = {}
        self.weak_evidence = None
        self.notes = []

    @staticmethod
    def level(p, at, swing_at=None, event_id=None):
        return Level(p.side, p.price_units, p.origin_ms, p.source_minute_ms,
                     at, swing_at, event_id)

    def extreme_after(self, target, bars):
        width = WIDTHS[self.timeframe]
        offset = (target.origin_ms - bars[0].open_ms) // width
        best = None
        for i in range(offset, len(bars)):
            p = point(bars[i], opposite(target.side))
            if ordered_opposite(target, p):
                best = better(best, p)
        return best

    def emit(self, bar, level, kind, protection, segment, parent):
        if level.qualified_at_ms >= bar.available_at_ms or protection is None:
            raise ValueError("invalid cycle break evidence")
        old = self.cycle_id
        reclaim = kind == "CHoCH" and self.phase == "transition"
        direction = "bullish" if level.side == "high" else "bearish"
        eid = f"cycle-v1:{self.timeframe}:{self.method}:{self.scope}:{segment}:{bar.available_at_ms}"
        strong = self.level(protection, bar.available_at_ms, event_id=eid)
        e = Break(eid, self.timeframe, self.method, segment,
                  "Failed CHoCH" if reclaim else kind, direction, level,
                  bar.available_at_ms, bar.open_ms, bar.close_units, strong)
        self.reset()
        self.cycle_id = eid
        self.started_at, self.start_open = bar.available_at_ms, bar.open_ms
        self.direction, self.last_kind = direction, e.kind
        self.phase = "transition" if kind == "CHoCH" and not reclaim else "confirmed"
        self.strong = strong
        self.impulse = point(bar, level.side)
        return CycleEvent(e, self.scope, old, eid, parent, reclaim)

    def advance(self, bar, bars, observations, segment, parent=None, child=None):
        """Break prior levels first; admit current-close evidence afterwards.

        Internal uses base swings; external uses rank-2 observations or a
        proven opposite child reversal from a BOS inside the parent cycle.
        """
        self.notes = []
        at = bar.available_at_ms
        event = None
        if self.strong is None:
            crossed = [q for q in self.bootstrap.values() if beyond(bar.close_units, q)]
            if len(crossed) > 1:
                raise ValueError("inconsistent initialization references")
            if crossed:
                q = crossed[0]
                self.bootstrap.pop(q.side)
                p = self.extreme_after(q, bars)
                if p is not None:
                    event = self.emit(bar, q, "initial_break", p, segment, parent)
                else:
                    self.notes.append("bootstrap_without_ordered_protection")
        elif beyond(bar.close_units, self.strong):
            p = self.extreme_after(self.strong, bars)
            if p is not None:
                event = self.emit(bar, self.strong, "CHoCH", p, segment, parent)
            else:
                # Invalidate explicitly rather than fabricate a reversal wick.
                self.reset()
                self.notes.append("protection_invalidated_without_ordered_reversal_origin")
        elif self.weak is not None:
            p = point(bar, opposite(self.weak.side))
            if ordered_opposite(self.weak, p):
                self.pullback = better(self.pullback, p)
            if beyond(bar.close_units, self.weak):
                event = self.emit(bar, self.weak, "BOS", self.pullback, segment, parent)
        else:
            self.impulse = better(self.impulse, point(bar, self.impulse.side))
            ref = self.correction
            evidence = None
            if ref is not None and beyond(bar.close_units, ref):
                self.correction = None
                evidence = ("corrective_reference_close", ref.source_minute_ms, ref.qualified_at_ms, None)
            for s in observations:
                if geometry(s) == self.impulse:
                    evidence = ("exact_impulse_swing", s.source_minute_ms, s.available_at_ms, None)
            if child is not None:
                e = child.event
                if (e.direction != self.direction and e.kind in ("CHoCH", "Failed CHoCH")
                        and self.start_open <= e.level.source_minute_ms <= self.impulse.source_minute_ms):
                    evidence = ("child_protected_reversal", e.level.source_minute_ms,
                                e.confirmed_at_ms, e.event_id)
            if evidence is not None:
                p = self.extreme_after(self.impulse, bars)
                if p is not None:
                    self.weak = self.level(self.impulse, at, evidence[2])
                    self.pullback = p
                    self.weak_evidence = {"kind": evidence[0], "source_minute_ms": evidence[1],
                                          "evidence_at_ms": evidence[2], "child_event_id": evidence[3],
                                          "qualified_at_ms": at}
                    self.correction = None
                else:
                    self.notes.append("correction_without_ordered_pullback")
        for s in observations:
            if self.strong is None:
                self.bootstrap.pop(s.side, None)
                if not beyond(bar.close_units, s):
                    self.bootstrap[s.side] = self.level(s, at, s.available_at_ms)
            elif (self.weak is None and s.side == opposite(self.impulse.side)
                  and s.source_minute_ms >= self.start_open):
                self.correction = None if beyond(bar.close_units, s) else self.level(s, at, s.available_at_ms)
        return event

    def snapshot(self):
        def record(p):
            return asdict(p) if p is not None else None
        return {"scope": self.scope, "cycle_id": self.cycle_id, "started_at_ms": self.started_at,
                "direction": self.direction, "phase": self.phase, "strong": record(self.strong),
                "weak": record(self.weak), "impulse": record(self.impulse),
                "pullback": record(self.pullback), "correction": record(self.correction),
                "weak_evidence": self.weak_evidence, "diagnostics": tuple(self.notes)}


class NestedStructure:
    """Two concurrent cycles per timeframe, with temporal ownership.

    Child events belong to the parent active before the close. A parent break
    neither erases nor replays child state. No rank-only supersession, timeout,
    automatic promotion or retrospective event relabeling.
    """
    def __init__(self, timeframe, method="previous_wick"):
        if timeframe not in WIDTHS or method not in METHODS:
            raise ValueError("unsupported nested structure")
        self.timeframe, self.method = timeframe, method
        self.external = Cycle(timeframe, method, "external")
        self.internal = Cycle(timeframe, method, "internal")
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = []
        self.history = {s: deque(maxlen=3) for s in ("high", "low")}
        self.last_source, self.last_side = -1, None
        self.external.reset()
        self.internal.reset()

    def update(self, bar, base):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid nested candle order")
        gap = self.last is not None and bar.open_ms != self.last + width
        self.last = bar.open_ms
        reset = gap or not bar.complete or not bar.trade_count
        if reset:
            self._reset()
        if not bar.complete or not bar.trade_count:
            if base:
                raise ValueError("swing on unusable candle")
            self.external.notes.append("discontinuity")
            self.internal.notes.append("discontinuity")
            return ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        ranked = []
        for s in base:
            offset = s.origin_ms - self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != self.method or s.segment != self.segment
                    or s.rank != 1 or s.side not in self.history or s.available_at_ms != bar.available_at_ms
                    or offset < 0 or offset % width or s.origin_ms > bar.open_ms
                    or s.source_minute_ms <= self.last_source or s.side == self.last_side
                    or point(self.bars[offset // width], s.side) != geometry(s)):
                raise ValueError("invalid nested base swing provenance")
            self.last_source, self.last_side = s.source_minute_ms, s.side
            h = self.history[s.side]
            h.append(s)
            if len(h) == 3:
                a, b, c = h
                if (b.price_units > max(a.price_units, c.price_units) if s.side == "high"
                        else b.price_units < min(a.price_units, c.price_units)):
                    ranked.append(replace(b, rank=2, available_at_ms=bar.available_at_ms))
        owner = self.external.cycle_id
        child_proven = (self.internal.last_kind == "BOS" and self.external.started_at is not None
                        and self.internal.started_at >= self.external.started_at
                        and self.internal.direction == self.external.direction)
        inner = self.internal.advance(bar, self.bars, base, self.segment, owner)
        outer = self.external.advance(bar, self.bars, ranked, self.segment,
                                      child=inner if child_proven else None)
        if reset:
            self.external.notes.append("discontinuity")
            self.internal.notes.append("discontinuity")
        return tuple(e for e in (outer, inner) if e is not None)

    def snapshot(self):
        internal = self.internal.snapshot()
        internal["parent_cycle_id"] = self.external.cycle_id
        return {"segment": self.segment, "external": self.external.snapshot(), "internal": internal}


class CycleStudy:
    def __init__(self, timeframe, method="previous_wick", read_minutes=None):
        self.machine = NestedStructure(timeframe, method)
        self.detector = MinutePW(timeframe) if method == "minute_pw" else RelativePullbackStudy(timeframe)
        self.read_minutes = read_minutes

    def update(self, bar):
        base = (self.detector.update(bar, self.read_minutes) if isinstance(self.detector, MinutePW)
                else self.detector.update(bar))
        events = self.machine.update(bar, base)
        return base, events, self.machine.snapshot()
