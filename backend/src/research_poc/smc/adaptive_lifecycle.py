"""Adaptive SMC V2: confirmed structure and active progression are separate."""
from dataclasses import asdict, dataclass

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import positive_leg
from research_poc.smc.adaptive_structure import AdaptiveStructure
from research_poc.smc.internal import Break, Level, beyond, point

VERSION = 2


@dataclass(frozen=True, slots=True)
class LifecycleBreak:
    event: Break
    basis: str
    before: str
    after: str
    confirmed_before: str | None
    confirmed_after: str | None
    phase_direction_before: str | None
    phase_direction_after: str | None


class AdaptiveLifecycle(AdaptiveStructure):
    """Reuse V1 geometry/admission; never reuse its event state machine.

    direction: proposed direction in initial/transition, established otherwise.
    confirmed: last BOS-confirmed direction, historical during transition.
    active_direction: last actual active reference/primary break.
    strong: phase-owned protection (provisional outside confirmed phase).
    target: independent continuation reference, frozen in initial/transition.
    """
    def _reset(self):
        super()._reset()
        self.confirmed = self.active_direction = None
        self.target = None
        self.phase_open = None

    @staticmethod
    def _direction(ref):
        return "bullish" if ref.side == "high" else "bearish"

    def _admit(self, s, bar):
        super()._admit(s, bar)
        ref = self.references.get(s.side)
        if (ref is None or ref.source_minute_ms != s.source_minute_ms
                or ref.qualified_at_ms != bar.available_at_ms):
            return
        if (self.direction != self._direction(ref) or self.phase_open is None
                or ref.origin_ms < self.phase_open):
            return
        if self.target is not None:
            if self.phase != "confirmed":
                self.notes.append("provisional_target_preserved")
                return
            self._retain(self.target, bar.close_units)
            self.notes.append("continuation_target_superseded")
        self.target = ref
        self.notes.append("continuation_target_qualified")

    def _primary(self, bar, ref, kind, basis):
        at = bar.available_at_ms
        before, confirmed, direction = self.phase, self.confirmed, self.direction
        new_direction = self._direction(ref)
        p = self._extreme(ref)
        if p is None:
            self.notes.append("primary_cross_without_ordered_protection")
            self._retain(self.strong, bar.close_units)
            self._retain(self.target, bar.close_units)
            self.direction = self.confirmed = self.strong = self.target = self.phase_open = None
            self.phase = "unresolved"
            return None
        eid = f"adaptive-smc-v2:{self.timeframe}:{self.profile}:{self.segment}:{at}"
        new = Level(p.side,p.price_units,p.origin_ms,p.source_minute_ms,at,None,eid)
        self._retain(self.strong,bar.close_units)
        self._retain(self.target,bar.close_units)
        self.strong, self.target = new, None
        self.direction = new_direction
        self.phase_open = bar.open_ms
        if kind in ("initial_break","Initial Reset"):
            self.phase, self.confirmed = "initial", None
        elif kind == "CHoCH":
            self.phase = "transition"
        else:
            self.phase, self.confirmed = "confirmed", new_direction
        e = Break(eid,self.timeframe,"previous_wick",self.segment,kind,new_direction,
                  ref,at,bar.open_ms,bar.close_units,new)
        return LifecycleBreak(e,basis,before,self.phase,confirmed,self.confirmed,
                              direction,self.direction)

    def update(self,bar,selected):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid lifecycle candle order")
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
                    or s.available_at_ms != at or offset < 0 or offset % width
                    or s.origin_ms > bar.open_ms
                    or (self.previous is not None and not positive_leg(self.previous,s))):
                raise ValueError("invalid lifecycle selected provenance")
            p = point(self.bars[offset//width],s.side)
            if (p.price_units,p.source_minute_ms)!=(s.price_units,s.source_minute_ms):
                raise ValueError("invalid lifecycle selected geometry")
            self.previous = s
        for side, level in tuple(self.context.items()):
            if beyond(bar.close_units,level):
                del self.context[side]
                self.notes.append("context_close_broken_"+side)
        crossed = [r for r in self.references.values() if beyond(bar.close_units,r)]
        if len(crossed)>1:
            raise ValueError("inconsistent lifecycle active references")
        ref = None
        kind = None
        basis = "selected_reference"
        if self.strong is not None and beyond(bar.close_units,self.strong):
            ref, basis = self.strong, "protected_level"
            kind = {"initial":"Initial Reset","confirmed":"CHoCH",
                    "transition":"Failed CHoCH"}[self.phase]
        elif self.target is not None and beyond(bar.close_units,self.target):
            ref, kind = self.target, "BOS"
        elif crossed:
            ref = crossed[0]
            kind = "initial_break" if self.phase=="unresolved" else "Reference Break"
        out = None
        if ref is not None:
            if ref.qualified_at_ms >= at:
                raise ValueError("same-close lifecycle break")
            self.active_direction = self._direction(ref)
            if kind == "Reference Break":
                # No promotion or phase mutation. In particular a smaller
                # countertrend reference cannot invalidate a transition.
                e = Break(f"adaptive-smc-v2:{self.timeframe}:{self.profile}:{self.segment}:{at}",
                          self.timeframe,"previous_wick",self.segment,kind,self.active_direction,
                          ref,at,bar.open_ms,bar.close_units,None)
                out = LifecycleBreak(e,basis,self.phase,self.phase,self.confirmed,self.confirmed,
                                     self.direction,self.direction)
                self.notes.append("reference_break_without_primary_change")
            else:
                out = self._primary(bar,ref,kind,basis)
            for side,r in tuple(self.references.items()):
                if beyond(bar.close_units,r):
                    self.references.pop(side)
                    self.pullbacks.pop(side)
                    self.notes.append("active_reference_consumed")
                elif kind != "Reference Break" and r.source_minute_ms <= ref.source_minute_ms:
                    self._retire(side,bar.close_units)
                    self.notes.append("prebreak_reference_retired")
        # Admit only after break evaluation. Even a new pivot at the same
        # close as a primary event cannot be consumed on that close.
        for s in selected:
            self._admit(s,bar)
        return (out,) if out is not None else ()

    def snapshot(self):
        result = super().snapshot()
        result.update(confirmed_direction=self.confirmed,active_direction=self.active_direction,
                      continuation_target=asdict(self.target) if self.target else None,
                      phase_open_ms=self.phase_open)
        return result
