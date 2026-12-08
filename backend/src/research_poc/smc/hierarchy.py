"""Causal hierarchical qualification, independent of break/protection state."""
from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.swings import Swing, classify


@dataclass(frozen=True, slots=True)
class SelectedTurn(Swing):
    evidence_at_ms: int
    bridge: bool
    left_anchor_ms: int | None
    right_anchor_ms: int


class Hierarchy:
    """Strict same-side promotion, then causal chronological alternating path.

    Ranked observations are never removed. Selected turns use a watermark
    from both lower-rank streams, so a late promotion cannot insert a turn
    before a previously selected one. Consecutive same-side ranked anchors
    prefer a genuine intervening opposite base swing; if unavailable, use
    the actual ordered candle extreme (rank 0, not an ICT pivot).
    """
    def __init__(self, timeframe, method, rank):
        if timeframe not in WIDTHS or method not in ('three_bar', 'previous_wick', 'minute_pw') or rank not in (2, 3):
            raise ValueError('unsupported hierarchy study')
        self.timeframe, self.method, self.rank = timeframe, method, rank
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = []
        self.history = {(r, side): deque(maxlen=3) for r in range(1, self.rank + 1) for side in ('high', 'low')}
        self.base = {'high': [], 'low': []}
        self.sources = {'high': [], 'low': []}
        self.pending = []
        self.last_turn = None
        self.prices = {}
        self.notes = []
        self.watermark = None

    def _promote(self, s, at, ranked):
        h = self.history[s.rank, s.side]
        if h and s.source_minute_ms <= h[-1].source_minute_ms:
            raise ValueError('unordered same-side hierarchy input')
        h.append(s)
        if s.rank == self.rank:
            ranked.append(s)
            heappush(self.pending, (s.source_minute_ms, s.side, s))
        elif len(h) == 3:
            a, b, c = h
            qualifies = b.price_units > max(a.price_units, c.price_units) if s.side == 'high' else b.price_units < min(a.price_units, c.price_units)
            if qualifies:
                upper = self.history[s.rank + 1, s.side]
                self._promote(Swing(self.timeframe, self.method, self.segment, s.rank + 1,
                                    s.side, b.price_units, b.origin_ms, b.source_minute_ms, at,
                                    classify(s.side, b.price_units, upper[-1].price_units if upper else None)), at, ranked)

    @staticmethod
    def _valid_leg(a, b):
        return a.source_minute_ms < b.source_minute_ms and a.side != b.side and (
            a.price_units > b.price_units if a.side == 'high' else a.price_units < b.price_units)

    def _select(self, s, at, out, bridge=False, left=None, right=None):
        if self.last_turn and not self._valid_leg(self.last_turn, s):
            raise ValueError('invalid selected leg')
        e = SelectedTurn(self.timeframe, self.method, self.segment, s.rank, s.side,
                         s.price_units, s.origin_ms, s.source_minute_ms, at,
                         classify(s.side, s.price_units, self.prices.get(s.side)),
                         s.available_at_ms, bridge, left, s.source_minute_ms if right is None else right)
        self.last_turn = e
        self.prices[e.side] = e.price_units
        out.append(e)

    def _anchor(self, s, at, selected):
        a = self.last_turn
        if a is None or self._valid_leg(a, s):
            self._select(s, at, selected)
            return
        if s.side != a.side:
            self.notes.append('nonpositive_ranked_leg')
            return
        other = 'low' if s.side == 'high' else 'high'
        lo = bisect_right(self.sources[other], a.source_minute_ms)
        hi = bisect_left(self.sources[other], s.source_minute_ms)
        options = self.base[other][lo:hi]
        if options:
            b = min(options, key=lambda v: (v.price_units if other == 'low' else -v.price_units, v.source_minute_ms))
            if self._valid_leg(a, b) and self._valid_leg(b, s):
                self._select(b, at, selected, True, a.source_minute_ms, s.source_minute_ms)
                self._select(s, at, selected)
                return
        # A three-candle pivot can miss the actual turning extreme (e.g. a
        # large preceding outside bar). Use only observed, ordered geometry.
        # Do not assign an ICT rank to this fallback.
        width = WIDTHS[self.timeframe]
        start = (a.origin_ms - self.bars[0].open_ms) // width
        stop = (s.origin_ms - self.bars[0].open_ms) // width + 1
        candidates = []
        for bar in self.bars[start:stop]:
            source = getattr(bar, other + '_source_ms')
            if a.source_minute_ms < source < s.source_minute_ms:
                candidates.append(Swing(self.timeframe, self.method, self.segment, 0, other,
                                        getattr(bar, other + '_units'), bar.open_ms, source,
                                        bar.available_at_ms, 'L' if other == 'low' else 'H'))
        if candidates:
            b = min(candidates, key=lambda v: (v.price_units if other == 'low' else -v.price_units, v.source_minute_ms))
            if self._valid_leg(a, b) and self._valid_leg(b, s):
                self._select(b, at, selected, True, a.source_minute_ms, s.source_minute_ms)
                self._select(s, at, selected)
                self.notes.append('intervening_candle_extreme')
                return
        self.notes.append('no_valid_intervening_swing')

    def update(self, bar, base_swings):
        width = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError('invalid hierarchy candle order')
        gap = self.last is not None and bar.open_ms != self.last + width
        self.last = bar.open_ms
        self.notes = []
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
            self.notes.append('discontinuity')
        if not bar.complete or not bar.trade_count:
            if base_swings:
                raise ValueError('swing on unusable candle')
            return (), ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        ranked, selected = [], []
        at = bar.available_at_ms
        for s in base_swings:
            offset = s.origin_ms - self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != self.method or s.segment != self.segment
                    or s.rank != 1 or s.side not in ('high', 'low') or s.available_at_ms != at
                    or offset < 0 or offset % width or s.origin_ms > bar.open_ms):
                raise ValueError('invalid base swing provenance')
            origin = self.bars[offset // width]
            if (s.price_units != getattr(origin, s.side + '_units') or
                    s.source_minute_ms != getattr(origin, s.side + '_source_ms')):
                raise ValueError('invalid base swing geometry')
            self.base[s.side].append(s)
            self.sources[s.side].append(s.source_minute_ms)
            self._promote(Swing(self.timeframe, self.method, self.segment, 1, s.side,
                                s.price_units, s.origin_ms, s.source_minute_ms, at, s.classification), at, ranked)
        parents = [self.history[self.rank - 1, side] for side in ('high', 'low')]
        if all(parents):
            self.watermark = min(h[-1].source_minute_ms for h in parents)
            while self.pending and self.pending[0][0] < self.watermark:
                source, _, anchor = heappop(self.pending)
                if self.pending and self.pending[0][0] == source:
                    heappop(self.pending)
                    self.notes.append('same_minute_ranked_ambiguity')
                    continue
                self._anchor(anchor, at, selected)
        return tuple(ranked), tuple(selected)

    def snapshot(self):
        return {'segment': self.segment, 'rank': self.rank, 'pending': len(self.pending),
                'watermark': self.watermark, 'last_selected': self.last_turn,
                'diagnostics': tuple(self.notes)}


class HierarchyStudy:
    def __init__(self, timeframe, method, rank, read_minutes=None):
        from research_poc.smc.swings import SwingStudy
        from research_poc.smc.relative_pullback import RelativePullbackStudy
        from research_poc.smc.minute_pw import MinutePW
        self.machine = Hierarchy(timeframe, method, rank)
        self.detector = (SwingStudy(timeframe) if method == 'three_bar' else
                         MinutePW(timeframe) if method == 'minute_pw' else RelativePullbackStudy(timeframe))
        self.method = method
        self.read_minutes = read_minutes

    def update(self, bar):
        swings = self.detector.update(bar, self.read_minutes) if self.method == 'minute_pw' else self.detector.update(bar)
        ranked, selected = self.machine.update(bar, tuple(s for s in swings if s.rank == 1))
        return ranked, selected, self.machine.snapshot()
