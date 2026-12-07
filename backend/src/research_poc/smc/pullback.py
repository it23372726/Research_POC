"""Alternating candle-relationship swing candidate; not BOS/CHoCH."""
from dataclasses import dataclass

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.swings import Swing, classify

METHOD = "pullback"


@dataclass(frozen=True, slots=True)
class SelectedSwing(Swing):
    pullback_price_units: int
    trigger_open_ms: int

    @property
    def label(self):
        return "H" if self.side == "high" else "L"


class PullbackStudy:
    """Track one unfinished leg; confirm by opposing wick breach of its anchor.

    Anchor = candle of the most extreme observed wick in the active leg.
    Extend before testing reversal; an outside extension defers reversal.
    No same-bar path inference, price-distance or duration threshold.
    """
    method = METHOD

    def __init__(self, timeframe):
        if timeframe not in WIDTHS:
            raise ValueError("unsupported timeframe")
        self.timeframe = timeframe
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.previous = None
        self.anchor = None
        self.side = None
        self.final_prices = {}
        self.deferred = False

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
            self.deferred = up and down
            return ()
        a = self.anchor
        high = self.side == "high"
        extends = bar.high_units > a.high_units if high else bar.low_units < a.low_units
        reverses = bar.low_units < a.low_units if high else bar.high_units > a.high_units
        if extends:
            self.anchor = bar
            self.deferred = reverses
            return ()
        if not reverses:
            return ()
        price = a.high_units if high else a.low_units
        source = a.high_source_ms if high else a.low_source_ms
        event = SelectedSwing(self.timeframe, METHOD, self.segment, 1, self.side,
                              price, a.open_ms, source, bar.available_at_ms,
                              classify(self.side, price, self.final_prices.get(self.side)),
                              a.low_units if high else a.high_units, bar.open_ms)
        self.final_prices[self.side] = price
        self.side = "low" if high else "high"
        self.anchor = bar
        return (event,)

    def snapshot(self):
        """Current provisional state only; never an emitted swing."""
        a = self.anchor
        return {"segment": self.segment, "side": self.side,
                "origin_ms": a.open_ms if a else None,
                "price_units": getattr(a, self.side + "_units") if a else None,
                "pullback_price_units": (a.low_units if self.side == "high" else a.high_units) if a else None,
                "deferred": self.deferred}
