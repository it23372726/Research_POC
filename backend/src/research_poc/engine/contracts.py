"""Versioned engine contracts; no chart, HTTP, or storage dependencies."""
from dataclasses import dataclass
from typing import Protocol

SCHEMA_VERSION = 1
M15 = 900000
H4 = 14400000
WIDTHS = {"15m": M15, "4h": H4}


@dataclass(frozen=True, slots=True)
class CompletedCandle:
    timeframe: str
    open_ms: int
    available_at_ms: int
    open_units: int
    high_units: int
    low_units: int
    close_units: int
    high_source_ms: int
    low_source_ms: int
    trade_count: int
    complete: bool

    def __post_init__(self):
        width = WIDTHS.get(self.timeframe)
        if width is None or any(type(v) is not int for v in (
                self.open_ms, self.available_at_ms, self.open_units, self.high_units,
                self.low_units, self.close_units, self.high_source_ms, self.low_source_ms, self.trade_count)):
            raise ValueError("invalid completed candle types")
        if (self.open_ms < 0 or self.open_ms % width or self.available_at_ms != self.open_ms+width
                or not 0 < self.low_units <= min(self.open_units, self.close_units)
                or max(self.open_units, self.close_units) > self.high_units
                or self.trade_count < 0 or type(self.complete) is not bool
                or not self.open_ms <= self.high_source_ms < self.available_at_ms
                or not self.open_ms <= self.low_source_ms < self.available_at_ms
                or self.high_source_ms % 60000 or self.low_source_ms % 60000):
            raise ValueError("invalid completed candle geometry or timing")

    @classmethod
    def from_row(cls, timeframe, row):
        if row["is_closed"] is not True:
            raise ValueError("developing candles are not engine inputs")
        return cls(timeframe, row["open_time_ms"], row["available_at_ms"],
                   row["open_price_units"], row["high_price_units"], row["low_price_units"],
                   row["close_price_units"], row["high_source_ms"], row["low_source_ms"],
                   row["trade_count"], row["is_complete"])


@dataclass(frozen=True, slots=True)
class DecisionBatch:
    at_ms: int
    decision: CompletedCandle | None
    context_due: bool
    context: CompletedCandle | None

    def __post_init__(self):
        if type(self.at_ms) is not int or self.at_ms <= 0 or self.at_ms % M15:
            raise ValueError("invalid decision boundary")
        if self.context_due is not (self.at_ms % H4 == 0):
            raise ValueError("invalid context schedule")
        for candle, tf in ((self.decision, "15m"), (self.context, "4h")):
            if candle is not None and (candle.timeframe != tf or candle.available_at_ms != self.at_ms):
                raise ValueError("candle not available at decision boundary")
        if self.context is not None and not self.context_due:
            raise ValueError("context not due")


@dataclass(frozen=True, slots=True)
class StructuralEvent:
    event_id: str
    kind: str
    timeframe: str
    direction: str
    level_price_units: int
    origin_ms: int
    qualified_at_ms: int
    confirmed_at_ms: int
    trigger_open_ms: int
    reason: str


@dataclass(frozen=True, slots=True)
class StructuralLevel:
    level_id: str
    timeframe: str
    role: str
    price_units: int
    origin_ms: int
    qualified_at_ms: int


@dataclass(frozen=True, slots=True)
class MarketStateSnapshot:
    at_ms: int
    decision_state: str
    context_state: str
    levels: tuple[StructuralLevel, ...]
    diagnostics: tuple[str, ...]


class Engine(Protocol):
    engine_id: str
    version: str

    def process(self, batch: DecisionBatch) -> tuple[tuple[StructuralEvent, ...], MarketStateSnapshot]:
        ...
