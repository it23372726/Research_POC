"""Experimental SMC progression derived from immutable adaptive turns.

This is active swing-scale structure, not a claim that an outer range broke.
"""
from dataclasses import asdict, dataclass

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import PROFILES, positive_leg
from research_poc.smc.internal import Break, Level, beyond, better, opposite, point

VERSION = 1


@dataclass(frozen=True, slots=True)
class ProgressionBreak:
    event: Break
    basis: str  # selected_reference or protected_level


class AdaptiveStructure:
    """Close-confirmed active references with independent retained context.

    References evolve with selected turns. Protection changes only at a
    structural event. Superseded, still intact boundaries are retained as
    an outermost-per-side context envelope, not another gate or BOS engine.
    """
    def __init__(self, timeframe, profile):
        if timeframe not in WIDTHS or profile not in PROFILES:
            raise ValueError("unsupported adaptive structure")
        self.timeframe, self.profile = timeframe, profile
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = []
        self.previous = None
        self.direction = None
        self.phase = "unresolved"
        self.strong = None
        self.references = {}
        self.pullbacks = {}
        self.context = {}
        self.notes = []

    def _origin_index(self, p):
        return (p.origin_ms - self.bars[0].open_ms) // WIDTHS[self.timeframe]

    def _extend(self, ref, best, bar):
        p = point(bar, opposite(ref.side))
        if p.source_minute_ms > ref.source_minute_ms and (
                p.price_units < ref.price_units if ref.side == "high" else p.price_units > ref.price_units):
            return better(best, p)
        return best

    def _extreme(self, ref):
        best = None
        for b in self.bars[self._origin_index(ref):]:
            best = self._extend(ref, best, b)
        return best

    def _retain(self, level, close):
        if level is None or beyond(close, level):
            return
        old = self.context.get(level.side)
        if old is None or better(old, level) is level:
            self.context[level.side] = level
            self.notes.append("context_retained_" + level.side)

    def _retire(self, side, close):
        ref = self.references.pop(side, None)
        self.pullbacks.pop(side, None)
        self._retain(ref, close)

    def _admit(self, s, bar):
        # A late-selected pivot crossed on any completed close since origin
        # is not a fresh target, even if price has subsequently reclaimed it.
        if any(beyond(b.close_units, s) for b in self.bars[self._origin_index(s):]):
            self.notes.append("selected_already_close_broken")
            return
        old = self.references.get(s.side)
        if old is not None:
            self._retire(s.side, bar.close_units)
            self.notes.append("active_reference_superseded")
        ref = Level(s.side, s.price_units, s.origin_ms, s.source_minute_ms,
                    s.available_at_ms, s.available_at_ms)
        self.references[s.side] = ref
        self.pullbacks[s.side] = self._extreme(ref)
        self.notes.append("active_reference_admitted")

    def update(self, bar, selected):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid adaptive structure candle order")
        gap = self.last is not None and bar.open_ms != self.last + width
        self.last = bar.open_ms
        self.notes = []
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
            self.notes.append("discontinuity")
        if not bar.complete or not bar.trade_count:
            if selected:
                raise ValueError("selected turn on unusable candle")
            return ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        at = bar.available_at_ms
        for s in selected:
            offset = s.origin_ms-self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != "previous_wick" or s.rank != 1
                    or s.segment != self.segment or s.side not in ("high","low")
                    or s.available_at_ms != at or offset < 0 or offset % width or s.origin_ms > bar.open_ms
                    or (self.previous is not None and not positive_leg(self.previous,s))):
                raise ValueError("invalid selected structure provenance")
            p = point(self.bars[offset//width],s.side)
            if (p.price_units,p.source_minute_ms)!=(s.price_units,s.source_minute_ms):
                raise ValueError("invalid selected structure geometry")
            self.previous = s
        # Break only pre-close eligible references/protection.
        for side, ref in self.references.items():
            self.pullbacks[side] = self._extend(ref,self.pullbacks[side],bar)
        for side, level in tuple(self.context.items()):
            if beyond(bar.close_units,level):
                del self.context[side]
                self.notes.append("context_close_broken_" + side)
        crossed = [r for r in self.references.values() if beyond(bar.close_units,r)]
        if len(crossed)>1:
            raise ValueError("inconsistent active reference range")
        protected_break = self.strong is not None and beyond(bar.close_units,self.strong)
        ref = self.strong if protected_break else crossed[0] if crossed else None
        out = ()
        if ref is not None:
            if ref.qualified_at_ms >= at:
                raise ValueError("same-close adaptive break")
            direction = "bullish" if ref.side == "high" else "bearish"
            prior = self.direction
            basis = "protected_level" if protected_break else "selected_reference"
            kind = ("initial_break" if prior is None else "BOS" if direction==prior else
                    "Failed CHoCH" if protected_break and self.phase=="transition" else "CHoCH")
            p = self._extreme(ref) if protected_break else self.pullbacks[ref.side]
            if p is None:
                # A genuine close crossing without an ordered opposing wick
                # cannot establish protection. Do not fabricate a level or
                # retain a disproven directional state; preserve the path.
                self.notes.append("break_without_ordered_protection")
                self.direction = None
                self.phase = "unresolved"
                self.strong = None
                for side, r in tuple(self.references.items()):
                    if beyond(bar.close_units, r):
                        self.references.pop(side)
                        self.pullbacks.pop(side)
                for swing in selected:
                    self._admit(swing, bar)
                return ()
            eid = f"adaptive-smc-v1:{self.timeframe}:{self.profile}:{self.segment}:{at}"
            new = Level(p.side,p.price_units,p.origin_ms,p.source_minute_ms,at,None,eid)
            self._retain(self.strong,bar.close_units)
            # All actually crossed active targets are consumed, including a
            # nearer reference when the same close also breaks protection.
            for side,r in tuple(self.references.items()):
                if beyond(bar.close_units,r):
                    self.references.pop(side)
                    self.pullbacks.pop(side)
                    self.notes.append("active_reference_consumed")
                elif r.source_minute_ms <= ref.source_minute_ms:
                    self._retire(side,bar.close_units)
                    self.notes.append("prebreak_reference_retired")
            self.strong = new
            self.direction = direction
            self.phase = ("initial" if kind=="initial_break" else
                          "transition" if kind=="CHoCH" else "confirmed")
            e = Break(eid,self.timeframe,"previous_wick",self.segment,kind,direction,
                      ref,at,bar.open_ms,bar.close_units,new)
            out = (ProgressionBreak(e,basis),)
        # New selected evidence can only affect later completed closes.
        for s in selected:
            self._admit(s,bar)
        return out

    def snapshot(self):
        def record(x):
            return asdict(x) if x is not None else None
        return {"segment":self.segment,"direction":self.direction,"phase":self.phase,
                "strong":record(self.strong),
                "references":{k:record(v) for k,v in self.references.items()},
                "context":{k:record(v) for k,v in self.context.items()},
                "diagnostics":tuple(self.notes)}
