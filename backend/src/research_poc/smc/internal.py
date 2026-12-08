"""Experimental close-confirmed Internal Structure; independent of swing detection."""
from dataclasses import asdict, dataclass

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.relative_pullback import RelativePullbackStudy
from research_poc.smc.minute_pw import MinutePW, MinuteCursor

VERSION = 1
METHODS = ("previous_wick", "minute_pw")


@dataclass(frozen=True, slots=True)
class Point:
    side: str
    price_units: int
    origin_ms: int
    source_minute_ms: int


@dataclass(frozen=True, slots=True)
class Level(Point):
    qualified_at_ms: int
    swing_available_at_ms: int | None
    established_by: str | None = None


@dataclass(frozen=True, slots=True)
class Break:
    event_id: str
    timeframe: str
    method: str
    segment: int
    kind: str
    direction: str
    level: Level
    confirmed_at_ms: int
    trigger_open_ms: int
    close_units: int
    protection: Level | None


def point(bar, side):
    return Point(side, getattr(bar, side + "_units"), bar.open_ms,
                 getattr(bar, side + "_source_ms"))


def opposite(side):
    return "low" if side == "high" else "high"


def beyond(close, p):
    return close > p.price_units if p.side == "high" else close < p.price_units


def better(old, new):
    if old is None or (new.price_units < old.price_units if new.side == "low" else new.price_units > old.price_units):
        return new
    return old


class InternalStructure:
    """One state machine for either detector. One break at most per close.

    Freeze an eligible target until broken or invalidated by CHoCH. Protect the
    actual intervening opposite extreme on continuation. New swing evidence
    becomes eligible only on later closes; never replay a close against it.
    """
    def __init__(self, timeframe, method="previous_wick"):
        if timeframe not in WIDTHS or method not in METHODS:
            raise ValueError("unsupported internal study")
        self.timeframe, self.method = timeframe, method
        self.last = None
        self.segment = 0
        self._reset()

    def _reset(self):
        self.direction = None
        self.phase = "unresolved"
        self.protected = None
        self.targets = {}
        self.pullbacks = {}
        self.latest = {}
        self.floor = -1
        self.bars = []
        self.last_source = -1
        self.last_side = None
        self.diagnostics = []

    def _extend(self, side, bar):
        level = self.targets[side]
        p = point(bar, opposite(side))
        if p.source_minute_ms > level.source_minute_ms and (
                p.price_units < level.price_units if side == "high" else p.price_units > level.price_units):
            self.pullbacks[side] = better(self.pullbacks[side], p)

    def _activate(self, swing, bar):
        side = swing.side
        if (side in self.targets or swing.source_minute_ms <= self.floor or beyond(bar.close_units, swing)
                or (self.protected is not None and (side == self.protected.side or
                    (swing.price_units <= self.protected.price_units if side == "high" else swing.price_units >= self.protected.price_units)))):
            return
        self.targets[side] = Level(side, swing.price_units, swing.origin_ms, swing.source_minute_ms,
                                   bar.available_at_ms, swing.available_at_ms)
        self.pullbacks[side] = None
        start = (swing.origin_ms - self.bars[0].open_ms) // WIDTHS[self.timeframe]
        for observation in self.bars[start:]:
            self._extend(side, observation)

    def _validate_swings(self, bar, swings):
        for s in swings:
            if (s.timeframe != self.timeframe or s.method != self.method or s.rank != 1
                    or s.segment != self.segment or s.side not in ("high", "low")
                    or s.available_at_ms != bar.available_at_ms or s.source_minute_ms <= self.last_source
                    or s.side == self.last_side or not self.bars[0].open_ms <= s.origin_ms <= bar.open_ms):
                raise ValueError("invalid swing sequence or availability")
            origin = self.bars[(s.origin_ms - self.bars[0].open_ms)//WIDTHS[self.timeframe]]
            if (origin.open_ms != s.origin_ms or point(origin, s.side) != Point(s.side, s.price_units, s.origin_ms, s.source_minute_ms)):
                raise ValueError("invalid swing provenance")
            self.last_source, self.last_side = s.source_minute_ms, s.side

    def update(self, bar: CompletedCandle, swings):
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid candle order or timeframe")
        gap = self.last is not None and bar.open_ms != self.last + WIDTHS[self.timeframe]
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
        self._validate_swings(bar, swings)
        # Only levels and pullback evidence already known before this close can qualify a break.
        ready = {side for side, p in self.pullbacks.items() if p is not None}
        for side in self.targets:
            self._extend(side, bar)  # current wick may refine an already established pullback
        self.latest = {side: s for side, s in self.latest.items() if not beyond(bar.close_units, s)}
        event = None
        if self.protected is not None and beyond(bar.close_units, self.protected):
            level = self.protected
            event = self._break(bar, level, "CHoCH", None)
            self.phase = "transition"
            self.protected = None
            self.floor = bar.open_ms - 1
            self.targets.clear()
            self.pullbacks.clear()
        else:
            crossed = [side for side, level in self.targets.items() if beyond(bar.close_units, level)]
            if len(crossed) > 1:
                raise ValueError("inconsistent eligible target range")
            if crossed:
                side = crossed[0]
                level = self.targets[side]
                if side not in ready:
                    self.diagnostics.append("break_without_prior_pullback")
                    del self.targets[side]
                    del self.pullbacks[side]
                else:
                    direction = "bullish" if side == "high" else "bearish"
                    kind = "BOS" if self.direction == direction else "initial_break"
                    event = self._break(bar, level, kind, self.pullbacks[side])
                    self.phase = "confirmed"
                    self.protected = event.protection
                    self.floor = max(level.source_minute_ms, self.protected.source_minute_ms)
                    self.targets.clear()
                    self.pullbacks.clear()
        # Newly finalized swings cannot trigger a break using this same close.
        for s in swings:
            self.latest.pop(s.side, None)
            if beyond(bar.close_units, s):
                self.diagnostics.append("swing_already_close_broken")
            else:
                self.latest[s.side] = s
        # While unprotected either direction can establish a valid cycle.
        # Once protected, only continuation targets can be activated.
        for side in ("high", "low"):
            s = self.latest.get(side)
            if s is not None and (event is not None or s in swings):
                self._activate(s, bar)
        return (event,) if event is not None else ()

    def _break(self, bar, level, kind, protection):
        if level.qualified_at_ms >= bar.available_at_ms:
            raise ValueError("same-close level consumption")
        direction = "bullish" if level.side == "high" else "bearish"
        event_id = f"{self.timeframe}:{self.method}:{self.segment}:{bar.available_at_ms}"
        promoted = None if protection is None else Level(
            protection.side, protection.price_units, protection.origin_ms,
            protection.source_minute_ms, bar.available_at_ms, None, event_id)
        self.direction = direction
        return Break(event_id, self.timeframe, self.method, self.segment, kind, direction,
                     level, bar.available_at_ms, bar.open_ms, bar.close_units, promoted)

    def snapshot(self):
        side = "high" if self.direction == "bullish" else "low"
        weak = self.targets.get(side) if self.protected is not None else None
        return {"segment": self.segment, "direction": self.direction, "phase": self.phase,
                "strong": asdict(self.protected) if self.protected else None,
                "weak": asdict(weak) if weak else None,
                "targets": {s: asdict(p) for s, p in self.targets.items()},
                "pullbacks": {s: asdict(p) if p else None for s, p in self.pullbacks.items()},
                "diagnostics": tuple(self.diagnostics)}


class InternalStudy:
    def __init__(self, timeframe, method="previous_wick", read_minutes=None):
        self.machine = InternalStructure(timeframe, method)
        self.detector = MinutePW(timeframe) if method == "minute_pw" else RelativePullbackStudy(timeframe)
        self.read_minutes = read_minutes

    def update(self, bar):
        swings = self.detector.update(bar, self.read_minutes) if isinstance(self.detector, MinutePW) else self.detector.update(bar)
        events = self.machine.update(bar, swings)
        return swings, events, self.machine.snapshot()


def bars_until(view, tf, end):
    cursor = None
    while True:
        page = view.store.query(tf, start_ms=0, end_ms=end, as_of_ms=end, direction="forward",
                                limit=5000, cursor_ms=cursor, include_incomplete=True)
        for row in page["rows"]:
            bar = CompletedCandle.from_row(tf, row)
            if bar.available_at_ms > end:
                raise ValueError("future candle")
            yield bar
        if not page["has_more"]:
            return
        nxt = page["next_cursor_ms"]
        if nxt is None or (cursor is not None and nxt <= cursor):
            raise ValueError("invalid page cursor")
        cursor = nxt


def studies(view, tf, end, minute_informed):
    result = {"previous_wick": InternalStudy(tf)}
    if minute_informed:
        from research_poc.smc.swing_review import minute_history
        if view.store.aggregation_version != 2:
            raise ValueError("V2 trade-aware geometry required")
        cursor = MinuteCursor(minute_history(view, 0, end))
        result["minute_pw"] = InternalStudy(tf, "minute_pw", cursor.read)
    return result
