"""External Swing Structure candidate, independent of internal bias/events."""
from dataclasses import asdict

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import Break, Level, Point, beyond, better, opposite, point

METHODS = ("previous_wick", "minute_pw")


class ExternalStructure:
    """Freeze a swing boundary after a close-confirmed corrective movement.

    Raw PW references supply correction evidence, not internal BOS/CHoCH.
    The first break initializes bias. A CHoCH changes bias and establishes
    reversal protection, with trend still transitional until continuation.
    """
    def __init__(self, timeframe, method="previous_wick"):
        if timeframe not in WIDTHS or method not in METHODS:
            raise ValueError("unsupported external candidate")
        self.timeframe, self.method = timeframe, method
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.direction = None
        self.phase = "unresolved"
        self.strong = self.weak = self.impulse = self.pullback = None
        self.correction = self.weak_evidence = None
        self.bootstrap = {}
        self.cycle_start = -1
        self.bars = []
        self.last_source = -1
        self.last_side = None
        self.diagnostics = []

    def _extreme_after(self, target, through):
        side = opposite(target.side)
        result = None
        width = WIDTHS[self.timeframe]
        start = (target.origin_ms - self.bars[0].open_ms) // width
        for b in self.bars[start:through]:
            p = point(b, side)
            if p.source_minute_ms > target.source_minute_ms:
                result = better(result, p)
        return result

    def _level(self, p, at, swing_at=None, event_id=None):
        return Level(p.side, p.price_units, p.origin_ms, p.source_minute_ms, at, swing_at, event_id)

    def _break(self, bar, level, kind, protection):
        if level.qualified_at_ms >= bar.available_at_ms or protection is None:
            raise ValueError("invalid break evidence")
        direction = "bullish" if level.side == "high" else "bearish"
        eid = f"external-v1:{self.timeframe}:{self.method}:{self.segment}:{bar.available_at_ms}"
        strong = self._level(protection, bar.available_at_ms, event_id=eid)
        event = Break(eid, self.timeframe, self.method, self.segment, kind, direction,
                      level, bar.available_at_ms, bar.open_ms, bar.close_units, strong)
        self.direction = direction
        self.phase = "transition" if kind == "CHoCH" else "confirmed"
        self.strong, self.weak, self.pullback = strong, None, None
        self.impulse = point(bar, level.side)
        self.correction = self.weak_evidence = None
        self.bootstrap.clear()
        self.cycle_start = bar.open_ms
        return event

    def update(self, bar, swings):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid candle order or timeframe")
        gap = self.last is not None and bar.open_ms != self.last + width
        self.last = bar.open_ms
        self.diagnostics = []
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
            self.diagnostics.append("discontinuity")
        if not bar.complete or not bar.trade_count:
            if swings:
                raise ValueError("swing on unusable candle")
            return ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        for s in swings:
            offset = s.origin_ms - self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != self.method or s.rank != 1
                    or s.segment != self.segment or s.side not in ("high", "low")
                    or s.available_at_ms != bar.available_at_ms or s.source_minute_ms <= self.last_source
                    or s.side == self.last_side or offset < 0 or offset % width or s.origin_ms > bar.open_ms):
                raise ValueError("invalid swing sequence")
            if point(self.bars[offset // width], s.side) != Point(s.side, s.price_units, s.origin_ms, s.source_minute_ms):
                raise ValueError("invalid swing geometry")
            self.last_side, self.last_source = s.side, s.source_minute_ms
        event = None
        if self.strong is None:
            for side, target in tuple(self.bootstrap.items()):
                if beyond(bar.close_units, target):
                    del self.bootstrap[side]
                    prior = self._extreme_after(target, -1)
                    if prior is not None and (prior.price_units < target.price_units if side == "high" else prior.price_units > target.price_units):
                        event = self._break(bar, target, "initial_break", self._extreme_after(target, None))
                        break
        elif beyond(bar.close_units, self.strong):
            event = self._break(bar, self.strong, "CHoCH", self._extreme_after(self.strong, None))
        elif self.weak is not None:
            p = point(bar, opposite(self.weak.side))
            if p.source_minute_ms > self.weak.source_minute_ms:
                self.pullback = better(self.pullback, p)
            if beyond(bar.close_units, self.weak):
                event = self._break(bar, self.weak, "BOS", self.pullback)
        else:
            side = self.impulse.side
            p = point(bar, side)
            if better(self.impulse, p) != self.impulse:
                self.impulse = p
            # The correction reference must have been known before this close.
            if self.correction is not None and beyond(bar.close_units, self.correction):
                ref = self.correction
                self.correction = None
                pullback = self._extreme_after(self.impulse, None)
                if pullback is not None and (pullback.price_units < self.impulse.price_units if side == "high" else pullback.price_units > self.impulse.price_units):
                    self.weak = self._level(self.impulse, bar.available_at_ms)
                    self.pullback = pullback
                    self.weak_evidence = {"reference": asdict(ref), "close_units": bar.close_units, "available_at_ms": bar.available_at_ms}
                else:
                    self.diagnostics.append("correction_without_ordered_extreme")
        # Newly finalized PW swings only supply references for later closes.
        for s in swings:
            if self.strong is None:
                self.bootstrap.pop(s.side, None)
                if not beyond(bar.close_units, s):
                    self.bootstrap[s.side] = self._level(s, bar.available_at_ms, s.available_at_ms)
            elif self.weak is None and s.side == opposite(self.impulse.side) and s.source_minute_ms >= self.cycle_start:
                self.correction = None if beyond(bar.close_units, s) else self._level(s, bar.available_at_ms, s.available_at_ms)
        return (event,) if event else ()

    def snapshot(self):
        def record(p):
            return asdict(p) if p else None
        return {"segment": self.segment, "direction": self.direction, "phase": self.phase,
                "strong": record(self.strong), "weak": record(self.weak), "impulse": record(self.impulse),
                "pullback": record(self.pullback), "correction": record(self.correction),
                "weak_evidence": self.weak_evidence, "diagnostics": tuple(self.diagnostics)}
