"""Experimental geometric SMC swing study; not a structural-break engine."""
from collections import deque
from dataclasses import dataclass

from research_poc.engine.contracts import CompletedCandle, WIDTHS

METHODS = ("three_bar", "close_confirmed")
VERSION = 1


@dataclass(frozen=True, slots=True)
class Swing:
    timeframe: str
    method: str
    segment: int
    rank: int
    side: str
    price_units: int
    origin_ms: int
    source_minute_ms: int
    available_at_ms: int
    classification: str

    @property
    def label(self):
        return ("ST", "IT", "LT")[self.rank - 1] + ("H" if self.side == "high" else "L")


def classify(side, price, previous):
    if previous is None:
        return "H" if side == "high" else "L"
    if price == previous:
        return "EQH" if side == "high" else "EQL"
    if side == "high":
        return "HH" if price > previous else "LH"
    return "HL" if price > previous else "LL"


class SwingStudy:
    """Same-side nested fractals. Events emitted once at actual availability.

    Strict comparisons: equal neighboring extremes are not fractal pivots.
    Equal non-neighboring qualified pivots are classified EQH/EQL. A dual
    high/low pivot is allowed; output order does not imply intrabar order.
    """
    def __init__(self, timeframe, method="three_bar"):
        if timeframe not in WIDTHS or method not in METHODS:
            raise ValueError("unsupported study")
        self.timeframe, self.method = timeframe, method
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = deque(maxlen=3)
        self.pending = {}
        self.history = {(r, s): deque(maxlen=3) for r in (1, 2, 3) for s in ("high", "low")}

    @staticmethod
    def _extreme(side, a, b, c):
        return b > max(a, c) if side == "high" else b < min(a, c)

    def _emit(self, rank, side, price, origin, source, at, output):
        h = self.history[rank, side]
        event = Swing(self.timeframe, self.method, self.segment, rank, side, price,
                      origin, source, at, classify(side, price, h[-1].price_units if h else None))
        h.append(event)
        output.append(event)
        if rank < 3 and len(h) == 3:
            a, b, c = h
            if self._extreme(side, a.price_units, b.price_units, c.price_units):
                self._emit(rank + 1, side, b.price_units, b.origin_ms, b.source_minute_ms, at, output)

    def update(self, bar: CompletedCandle):
        if bar.timeframe != self.timeframe:
            raise ValueError("timeframe mismatch")
        if self.last is not None and bar.open_ms <= self.last:
            raise ValueError("nonascending candles")
        gap = self.last is not None and bar.open_ms != self.last + WIDTHS[self.timeframe]
        self.last = bar.open_ms
        if gap or not bar.complete or bar.trade_count == 0:
            self._reset()
        if not bar.complete or bar.trade_count == 0:
            return ()
        if not self.bars:
            self.segment += 1
        output = []
        self.bars.append(bar)
        if self.method == "close_confirmed":
            for side, candidate in list(self.pending.items()):
                if (side == "high" and bar.high_units > candidate.high_units or
                        side == "low" and bar.low_units < candidate.low_units):
                    del self.pending[side]
        if len(self.bars) == 3:
            a, b, c = self.bars
            for side in ("high", "low"):
                if self._extreme(side, getattr(a, side + "_units"), getattr(b, side + "_units"),
                                 getattr(c, side + "_units")):
                    if self.method == "three_bar":
                        self._emit_bar(side, b, bar.available_at_ms, output)
                    else:
                        self.pending[side] = b
        if self.method == "close_confirmed":
            for side, candidate in list(self.pending.items()):
                if (side == "high" and bar.close_units < candidate.low_units or
                        side == "low" and bar.close_units > candidate.high_units):
                    self._emit_bar(side, candidate, bar.available_at_ms, output)
                    del self.pending[side]
        return tuple(output)

    def _emit_bar(self, side, bar, at, output):
        self._emit(1, side, getattr(bar, side + "_units"), bar.open_ms,
                   getattr(bar, side + "_source_ms"), at, output)
