"""Chronological, exact OHLCV aggregation from observed one-minute candles."""
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from types import MappingProxyType

from research_poc.core.candles import Candle1m, MAX_INT64, MINUTE_MS

AGGREGATION_VERSION = 2
SUPPORTED_AGGREGATION_VERSIONS = (1, 2)
INTERVALS = MappingProxyType({"5m": 5, "15m": 15, "30m": 30, "1h": 60,
                              "2h": 120, "4h": 240, "1d": 1440, "1w": 10080})
WEEK_ORIGIN_MS = 4 * 1440 * MINUTE_MS  # Monday 1970-01-05 00:00 UTC


def bucket_open(timestamp_ms: int, interval: str) -> int:
    width = INTERVALS[interval] * MINUTE_MS
    origin = WEEK_ORIGIN_MS if interval == "1w" else 0
    return origin + (timestamp_ms - origin) // width * width


@dataclass(frozen=True, slots=True)
class AggregatedCandle:
    open_time_ms: int
    close_time_ms: int  # nominal inclusive close, even when incomplete
    available_at_ms: int  # nominal exclusive boundary, not live receipt time
    open_price_units: int
    high_price_units: int
    low_price_units: int
    close_price_units: int
    base_volume_units: int
    quote_volume_units: int
    trade_count: int
    taker_buy_base_units: int
    taker_buy_quote_units: int
    first_input_ms: int
    last_input_ms: int
    high_source_ms: int
    low_source_ms: int
    observed_count: int
    expected_count: int
    is_closed: bool  # boundary reached at the caller's as-of time
    is_complete: bool  # closed AND all expected minute slots observed


class _Accumulator:
    __slots__ = ("start", "end", "expected", "first", "last", "high", "low",
                 "high_time", "low_time", "count", "base", "quote", "trades",
                 "taker_base", "taker_quote", "version", "price_first", "price_last", "has_trade")

    def __init__(self, candle: Candle1m, interval: str, version: int):
        self.start = bucket_open(candle.open_time_ms, interval)
        self.expected = INTERVALS[interval]
        self.end = self.start + self.expected * MINUTE_MS
        self.version = version
        self.first = self.last = self.price_first = self.price_last = candle
        self.has_trade = False
        self.high, self.low = candle.high_price_units, candle.low_price_units
        self.high_time = self.low_time = candle.open_time_ms
        self.count = 0
        self.base = self.quote = self.trades = self.taker_base = self.taker_quote = 0
        self.add(candle)

    def add(self, candle: Candle1m) -> None:
        self.last = candle
        self.count += 1
        active = candle.trade_count > 0
        if self.version == 2 and active and not self.has_trade:
            # The first traded minute supersedes provisional carried-price geometry.
            self.price_first = self.price_last = candle
            self.high, self.low = candle.high_price_units, candle.low_price_units
            self.high_time = self.low_time = candle.open_time_ms
        elif self.version == 1 or active or not self.has_trade:
            self.price_last = candle
            # Strict comparisons preserve earliest eligible wick provenance.
            if candle.high_price_units > self.high:
                self.high, self.high_time = candle.high_price_units, candle.open_time_ms
            if candle.low_price_units < self.low:
                self.low, self.low_time = candle.low_price_units, candle.open_time_ms
        self.has_trade |= active
        self.base += candle.base_volume_units
        self.quote += candle.quote_volume_units
        self.trades += candle.trade_count
        self.taker_base += candle.taker_buy_base_units
        self.taker_quote += candle.taker_buy_quote_units

    def finish(self, cutoff_ms: int) -> AggregatedCandle:
        if any(v > MAX_INT64 for v in (self.end, self.base, self.quote, self.trades,
                                        self.taker_base, self.taker_quote)):
            raise ValueError("aggregate exceeds int64")
        closed = self.end <= cutoff_ms
        return AggregatedCandle(
            self.start, self.end - 1, self.end, self.price_first.open_price_units,
            self.high, self.low, self.price_last.close_price_units, self.base, self.quote,
            self.trades, self.taker_base, self.taker_quote, self.first.open_time_ms,
            self.last.open_time_ms, self.high_time, self.low_time, self.count,
            self.expected, closed, closed and self.count == self.expected,
        )


def aggregate_many(candles: Iterable[Candle1m], intervals: Iterable[str], *,
                   cutoff_ms: int, include_open: bool = False,
                   aggregation_version: int = AGGREGATION_VERSION
                   ) -> Iterator[tuple[str, AggregatedCandle]]:
    """One pass, one accumulator per interval; never fabricate empty buckets.

    Only minute candles available at cutoff are consumed into aggregates.
    With include_open=True, the final observed partial bucket is emitted as
    nonclosed and incomplete. A closed bucket with missing slots is incomplete.
    V1 uses all observed minutes. V2 uses traded minutes for OHLC when any
    trades exist, otherwise observed carry geometry. Coverage and activity sums
    always include all observed minutes. Equal wick ties use earliest eligible
    minute, not tick time. Zero-trade bucket geometry is not traded geometry.
    """
    if type(aggregation_version) is not int or aggregation_version not in SUPPORTED_AGGREGATION_VERSIONS:
        raise ValueError("unsupported aggregation version")
    selected = tuple(intervals)
    if not selected or len(set(selected)) != len(selected) or any(t not in INTERVALS for t in selected):
        raise ValueError("invalid or duplicate intervals")
    if type(cutoff_ms) is not int or not 0 <= cutoff_ms <= MAX_INT64:
        raise ValueError("invalid cutoff")
    states = {}
    previous = -1
    for candle in candles:
        t = candle.open_time_ms
        if t <= previous:
            raise ValueError("duplicate or unordered input")
        previous = t
        if candle.available_at_ms > cutoff_ms:
            break
        for interval in selected:
            state = states.get(interval)
            if state is None or t >= state.end:
                if state is not None:
                    yield interval, state.finish(cutoff_ms)
                states[interval] = _Accumulator(candle, interval, aggregation_version)
            else:
                state.add(candle)
    for interval in selected:
        state = states.get(interval)
        if state is not None and (include_open or state.end <= cutoff_ms):
            yield interval, state.finish(cutoff_ms)
