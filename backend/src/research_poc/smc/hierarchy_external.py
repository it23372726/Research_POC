"""Experimental external breaks using qualified hierarchical swing references."""
from dataclasses import asdict
from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import Break, Level, Point, beyond, better, opposite, point


class HierarchyExternal:
    """Protect only an observed opposing extreme associated with a break.

    A newer eligible selected continuation swing may supersede Weak. Strong
    is not moved by swing arrivals. CHoCH requires a close through protection.
    The supersession policy is an experimental scale-selection interpretation.
    """
    def __init__(self, timeframe, method, rank):
        self.timeframe, self.method, self.rank = timeframe, method, rank
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.bars = []
        self.direction = None
        self.phase = 'unresolved'
        self.strong = self.weak = None
        self.references = {}
        self.floor = -1
        self.last_turn = None
        self.notes = []

    def _extreme(self, level):
        width = WIDTHS[self.timeframe]
        start = (level.origin_ms - self.bars[0].open_ms) // width
        best = None
        for bar in self.bars[start:]:
            p = point(bar, opposite(level.side))
            if p.source_minute_ms > level.source_minute_ms and (p.price_units < level.price_units if level.side == 'high' else p.price_units > level.price_units):
                best = better(best, p)
        return best

    def update(self, bar, selected):
        w = WIDTHS[self.timeframe]
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError('invalid external candle order')
        gap = self.last is not None and bar.open_ms != self.last + w
        self.last = bar.open_ms
        self.notes = []
        if gap or not bar.complete or not bar.trade_count:
            self._reset()
            self.notes.append('discontinuity')
        if not bar.complete or not bar.trade_count:
            if selected:
                raise ValueError('selected swing on unusable candle')
            return ()
        if not self.bars:
            self.segment += 1
        self.bars.append(bar)
        for s in selected:
            offset = s.origin_ms - self.bars[0].open_ms
            if (s.timeframe != self.timeframe or s.method != self.method or s.segment != self.segment
                    or s.side not in ('high', 'low') or s.rank not in (0, 1, self.rank)
                    or s.available_at_ms != bar.available_at_ms or s.evidence_at_ms > s.available_at_ms
                    or offset < 0 or offset % w or s.origin_ms > bar.open_ms
                    or (self.last_turn and (s.source_minute_ms <= self.last_turn.source_minute_ms or s.side == self.last_turn.side))):
                raise ValueError('invalid selected external reference')
            if point(self.bars[offset // w], s.side) != Point(s.side, s.price_units, s.origin_ms, s.source_minute_ms):
                raise ValueError('invalid selected geometry')
            self.last_turn = s
        level = kind = None
        if self.strong is not None:
            if beyond(bar.close_units, self.strong):
                level, kind = self.strong, 'CHoCH'
            elif self.weak is not None and beyond(bar.close_units, self.weak):
                level, kind = self.weak, 'BOS'
        else:
            crossed = [p for p in self.references.values() if beyond(bar.close_units, p)]
            if len(crossed) > 1:
                raise ValueError('inconsistent bootstrap range')
            if crossed:
                level, kind = crossed[0], 'initial_break'
        events = ()
        if level is not None:
            p = self._extreme(level)
            if p is None or level.qualified_at_ms >= bar.available_at_ms:
                raise ValueError('missing ordered protection evidence')
            direction = 'bullish' if level.side == 'high' else 'bearish'
            eid = f'hierarchy-external:{self.rank}:{self.timeframe}:{self.method}:{self.segment}:{bar.available_at_ms}'
            strong = Level(p.side, p.price_units, p.origin_ms, p.source_minute_ms, bar.available_at_ms, None, eid)
            events = (Break(eid, self.timeframe, self.method, self.segment, kind, direction, level,
                            bar.available_at_ms, bar.open_ms, bar.close_units, strong),)
            self.strong, self.weak = strong, None
            self.references.clear()
            self.direction = direction
            self.phase = 'transition' if kind == 'CHoCH' else 'confirmed'
            self.floor = max(bar.open_ms - 1, p.source_minute_ms)
        # Selection is causal but delayed. A selected swing already exceeded
        # at arrival cannot cause a retrospective break. Intervening unranked
        # extremes support geometry, but cannot themselves replace Weak.
        for s in selected:
            if s.bridge or s.source_minute_ms <= self.floor:
                continue
            if self.strong is not None and (s.side == self.strong.side or
                    (s.price_units <= self.strong.price_units if s.side == 'high' else s.price_units >= self.strong.price_units)):
                continue
            if beyond(bar.close_units, s):
                self.notes.append('selected_already_close_broken')
                continue
            if self._extreme(s) is None:
                self.notes.append('no_ordered_pullback')
                continue
            q = Level(s.side, s.price_units, s.origin_ms, s.source_minute_ms, bar.available_at_ms, s.available_at_ms)
            if self.strong is None:
                self.references[s.side] = q
            else:
                if self.weak is not None:
                    self.notes.append('weak_superseded_by_selected_swing')
                self.weak = q
        return events

    def snapshot(self):
        return {'segment': self.segment, 'direction': self.direction, 'phase': self.phase,
                'strong': asdict(self.strong) if self.strong else None,
                'weak': asdict(self.weak) if self.weak else None,
                'impulse': None, 'weak_evidence': None, 'diagnostics': tuple(self.notes)}
