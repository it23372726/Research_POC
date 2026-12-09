"""Continuous causal adaptive selection on PW observations; no break engine."""
from collections import deque
from dataclasses import dataclass
from math import log
from statistics import median

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.relative_pullback import RelativePullbackStudy
from research_poc.smc.swings import Swing, classify

VERSION = 1
WINDOW = 31
WARMUP = 15
PROFILES = {"fine": 1.5, "medium": 2.5, "coarse": 4.0}


def magnitude(a, b):
    return abs(log(b / a))


def positive_leg(a, b):
    return (a.side != b.side and a.source_minute_ms < b.source_minute_ms
            and (a.price_units > b.price_units if a.side == "high" else a.price_units < b.price_units))


def more_extreme(a, b):
    return b.price_units > a.price_units if a.side == "high" else b.price_units < a.price_units


@dataclass(frozen=True, slots=True)
class AdaptiveTurn(Swing):
    evidence_at_ms: int
    reversal_source_ms: int
    reversal_price_units: int
    scale: float
    threshold: float
    reversal_magnitude: float


class AdaptiveLegs:
    """Raw observation clock, prior-only rolling scale, immutable alternating turns.

    Scale is recomputed from prior valid adjacent raw legs at each observation,
    not frozen to an old range. A reversal must reach the threshold on the
    current opposite observation; the most extreme intervening opposite raw
    observation seeds the next leg. No historical pivot insertion or tail flush.
    """
    def __init__(self, timeframe, profile="medium"):
        if timeframe not in WIDTHS or profile not in PROFILES:
            raise ValueError("unsupported adaptive profile")
        self.timeframe, self.profile = timeframe, profile
        self.multiplier = PROFILES[profile]
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = []
        self.samples = deque(maxlen=WINDOW)
        self.previous = self.anchor = self.counter = self.last_selected = None
        self.prices = {}
        self.notes = []
        self.scale = None

    def update(self, bar, raw):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid adaptive candle order")
        gap = self.last is not None and bar.open_ms != self.last + width
        self.last = bar.open_ms
        self.notes = []
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
            self.notes.append("discontinuity")
        if not bar.complete or not bar.trade_count:
            if raw:
                raise ValueError("raw observation on unusable candle")
            return ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        out = []
        for s in raw:
            offset = s.origin_ms - self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != "previous_wick"
                    or s.segment != self.segment or s.rank != 1 or s.side not in ("high", "low")
                    or s.available_at_ms != bar.available_at_ms or offset < 0 or offset % width
                    or s.origin_ms > bar.open_ms or s.price_units <= 0
                    or (self.previous is not None and (s.source_minute_ms <= self.previous.source_minute_ms
                                                       or s.side == self.previous.side))):
                raise ValueError("invalid adaptive raw provenance")
            origin = self.bars[offset // width]
            if (s.price_units != getattr(origin, s.side + "_units")
                    or s.source_minute_ms != getattr(origin, s.side + "_source_ms")):
                raise ValueError("invalid adaptive raw geometry")
            # Current observation's incoming leg is excluded from its scale.
            self.scale = median(self.samples) if len(self.samples) >= WARMUP else None
            if self.scale is not None:
                self._observe(s, out)
            else:
                self.notes.append("warmup_observation")
            if self.previous is not None:
                if positive_leg(self.previous, s):
                    self.samples.append(magnitude(self.previous.price_units, s.price_units))
                else:
                    self.notes.append("nonpositive_raw_leg")
            self.previous = s
        return tuple(out)

    def _observe(self, s, out):
        a = self.anchor
        if a is None:
            self.anchor = s
            return
        if s.side == a.side:
            if more_extreme(a, s):
                self.anchor, self.counter = s, None
            return
        if not positive_leg(a, s):
            self.notes.append("nonpositive_candidate_reversal")
            return
        if self.counter is None or more_extreme(self.counter, s):
            self.counter = s
        distance = magnitude(a.price_units, s.price_units)
        threshold = self.multiplier * self.scale
        if distance < threshold:
            return
        e = AdaptiveTurn(self.timeframe, "previous_wick", self.segment, 1, a.side,
                         a.price_units, a.origin_ms, a.source_minute_ms, s.available_at_ms,
                         classify(a.side, a.price_units, self.prices.get(a.side)),
                         a.available_at_ms, s.source_minute_ms, s.price_units,
                         self.scale, threshold, distance)
        if self.last_selected is not None and not positive_leg(self.last_selected, e):
            raise ValueError("nonpositive selected adaptive leg")
        out.append(e)
        self.last_selected = e
        self.prices[e.side] = e.price_units
        self.anchor, self.counter = self.counter, None

    def snapshot(self):
        return {"segment": self.segment, "scale": self.scale,
                "sample_count": len(self.samples), "last_selected": self.last_selected,
                "pending": self.anchor, "diagnostics": tuple(self.notes)}


class AdaptiveStudy:
    def __init__(self, timeframe, profile="medium"):
        self.detector = RelativePullbackStudy(timeframe)
        self.machine = AdaptiveLegs(timeframe, profile)

    def update(self, bar):
        raw = self.detector.update(bar)
        selected = self.machine.update(bar, raw)
        return raw, selected, self.machine.snapshot()
