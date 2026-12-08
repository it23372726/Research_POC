"""Candidate v2: close-confirmed breaks of continuously updated internal swings."""
from dataclasses import asdict
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.internal import Break, Level, METHODS, InternalStudy, beyond, point
from research_poc.smc.minute_pw import MinuteCursor

VERSION = 2


class ResponsiveInternal:
    """Latest confirmed pivot on each side; no frozen protection gate.

    A close consumes at most one previously available reference. Subsequent
    swing arrivals replace references, never historical events. Direction is
    the direction of the last break; it is not external trend confirmation.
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
        self.targets = {}
        self.bars = []
        self.last_source = -1
        self.last_side = None
        self.diagnostics = []

    def update(self, bar: CompletedCandle, swings):
        if bar.timeframe != self.timeframe or (self.last is not None and bar.open_ms <= self.last):
            raise ValueError("invalid candle order or timeframe")
        width = WIDTHS[self.timeframe]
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
            if (s.timeframe != self.timeframe or s.method != self.method or s.rank != 1
                    or s.segment != self.segment or s.side not in ("high", "low")
                    or s.available_at_ms != bar.available_at_ms or s.source_minute_ms <= self.last_source
                    or s.side == self.last_side or not self.bars[0].open_ms <= s.origin_ms <= bar.open_ms
                    or (s.origin_ms-self.bars[0].open_ms) % width):
                raise ValueError("invalid swing sequence or availability")
            origin = self.bars[(s.origin_ms-self.bars[0].open_ms)//width]
            p = point(origin,s.side)
            if (p.price_units,p.origin_ms,p.source_minute_ms) != (s.price_units,s.origin_ms,s.source_minute_ms):
                raise ValueError("invalid swing provenance")
            self.last_source, self.last_side = s.source_minute_ms,s.side
        crossed = [p for p in self.targets.values() if beyond(bar.close_units,p)]
        if len(crossed)>1:
            raise ValueError("inconsistent internal reference range")
        events = ()
        if crossed:
            level = crossed[0]
            if level.qualified_at_ms >= bar.available_at_ms:
                raise ValueError("same-close reference consumption")
            direction = "bullish" if level.side == "high" else "bearish"
            kind = "initial_break" if self.direction is None else "BOS" if self.direction==direction else "CHoCH"
            event_id = f"internal-v2:{self.timeframe}:{self.method}:{self.segment}:{bar.available_at_ms}"
            events = (Break(event_id,self.timeframe,self.method,self.segment,kind,direction,level,
                            bar.available_at_ms,bar.open_ms,bar.close_units,None),)
            self.direction = direction
            del self.targets[level.side]
        # No same-close replay. Retire obsolete same-side reference even when
        # its successor was already beyond the close at qualification.
        for s in swings:
            if self.targets.pop(s.side,None) is not None:
                self.diagnostics.append("reference_superseded")
            if beyond(bar.close_units,s):
                self.diagnostics.append("swing_already_close_broken")
                continue
            self.targets[s.side] = Level(s.side,s.price_units,s.origin_ms,s.source_minute_ms,
                                         bar.available_at_ms,s.available_at_ms)
        return events

    def snapshot(self):
        return {"segment":self.segment,"direction":self.direction,
                "phase":"established" if self.direction else "unresolved",
                "strong":None,"weak":None,"targets":{s:asdict(p) for s,p in self.targets.items()},
                "diagnostics":tuple(self.diagnostics)}


class ResponsiveStudy(InternalStudy):
    def __init__(self,timeframe,method="previous_wick",read_minutes=None):
        super().__init__(timeframe,method,read_minutes)
        self.machine = ResponsiveInternal(timeframe,method)


def studies(view,tf,end,minute_informed):
    result = {"previous_wick":ResponsiveStudy(tf)}
    if minute_informed:
        from research_poc.smc.swing_review import minute_history
        if view.store.aggregation_version != 2:
            raise ValueError("V2 trade-aware geometry required")
        cursor = MinuteCursor(minute_history(view,0,end))
        result["minute_pw"] = ResponsiveStudy(tf,"minute_pw",cursor.read)
    return result
