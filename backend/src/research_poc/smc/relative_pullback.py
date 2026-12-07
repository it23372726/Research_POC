"""Experimental alternating swings with separate origin and pullback reference."""
from collections import deque
from dataclasses import dataclass

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.pullback import SelectedSwing
from research_poc.smc.swings import classify

METHODS = ("previous_wick", "previous_close")


@dataclass(frozen=True, slots=True)
class RelativeSwing(SelectedSwing):
    reference_open_ms: int


class RelativePullbackStudy:
    """One active leg, previous completed candle as corrective reference.

    Same-bar extension takes priority (no intrabar path assumptions).
    Monotone queues retain the actual opposite extreme after the origin,
    including observations before the qualifying candle. Final swings are
    immutable, emitted at most once per completed observation.
    """
    def __init__(self, timeframe, method="previous_wick"):
        if timeframe not in WIDTHS or method not in METHODS:
            raise ValueError("unsupported study")
        self.timeframe, self.method = timeframe, method
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.previous = None
        self.anchor = None
        self.side = None
        self.final_prices = {}
        self.highs = deque()
        self.lows = deque()
        self.deferred = False
        self.reference = None

    def _append(self, bar):
        while self.highs and self.highs[-1].high_units < bar.high_units:
            self.highs.pop()
        self.highs.append(bar)
        while self.lows and self.lows[-1].low_units > bar.low_units:
            self.lows.pop()
        self.lows.append(bar)

    def _trim(self):
        for q in (self.highs, self.lows):
            while q and q[0].open_ms <= self.anchor.open_ms:
                q.popleft()

    def update(self, bar: CompletedCandle):
        if bar.timeframe != self.timeframe:
            raise ValueError("timeframe mismatch")
        if self.last is not None and bar.open_ms <= self.last:
            raise ValueError("nonascending candles")
        gap = self.last is not None and bar.open_ms != self.last + WIDTHS[self.timeframe]
        self.last = bar.open_ms
        self.deferred = False
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
        if not bar.complete or not bar.trade_count:
            return ()
        previous = self.previous
        self.previous = bar
        if previous is None:
            self.segment += 1
            return ()
        if self.anchor is None:
            up = bar.high_units > previous.high_units
            down = bar.low_units < previous.low_units
            if up != down:
                self.side = "high" if up else "low"
                self.anchor = bar
                self.reference = bar
            self.deferred = up and down
            return ()
        a = self.anchor
        high = self.side == "high"
        extends = bar.high_units > a.high_units if high else bar.low_units < a.low_units
        level = previous.low_units if high else previous.high_units
        wick = bar.low_units if high else bar.high_units
        observation = wick if self.method == "previous_wick" else bar.close_units
        reverses = observation < level if high else observation > level
        wick_crosses = wick < level if high else wick > level
        self.reference = bar
        if extends:
            self.anchor = bar
            self.highs.clear()
            self.lows.clear()
            self.deferred = wick_crosses
            return ()
        self._append(bar)
        if not reverses:
            return ()
        price = a.high_units if high else a.low_units
        source = a.high_source_ms if high else a.low_source_ms
        event = RelativeSwing(self.timeframe, self.method, self.segment, 1, self.side,
                              price, a.open_ms, source, bar.available_at_ms,
                              classify(self.side, price, self.final_prices.get(self.side)),
                              level, bar.open_ms, previous.open_ms)
        self.final_prices[self.side] = price
        self.side = "low" if high else "high"
        self.anchor = self.lows[0] if high else self.highs[0]
        self._trim()
        return (event,)

    def snapshot(self):
        a, r = self.anchor, self.reference
        return {"segment": self.segment, "side": self.side,
                "origin_ms": a.open_ms if a else None,
                "price_units": getattr(a, self.side + "_units") if a else None,
                "pullback_price_units": (r.low_units if self.side == "high" else r.high_units) if r else None,
                "reference_open_ms": r.open_ms if r else None,
                "deferred": self.deferred}
