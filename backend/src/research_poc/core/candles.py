"""Exact BTCUSDT 1m candle contract, schema version 1.

Scales describe stored decimal precision, not exchange tick-size rules.
Historical availability is the interval boundary, not measured receipt time.
"""

from dataclasses import dataclass, fields
import re

SCHEMA_VERSION = 1
MINUTE_MS = 60_000
PRICE_PLACES = 2
BASE_VOLUME_PLACES = 3
QUOTE_VOLUME_PLACES = 5
MAX_INT64 = (1 << 63) - 1
_DECIMAL = re.compile(r"(-?)([0-9]+)(?:\.([0-9]+))?", re.ASCII)


def parse_units(value: str | int, places: int) -> int:
    """Parse decimal text exactly; reject rounding, floats and overflow."""
    if type(places) is not int or not 0 <= places <= 18:
        raise ValueError("invalid scale")
    if type(value) not in (str, int):
        raise ValueError("expected decimal text or integer")
    match = _DECIMAL.fullmatch(str(value))
    if match is None:
        raise ValueError("invalid decimal text")
    sign, whole, fraction = match.groups()
    fraction = (fraction or "").rstrip("0")
    if len(fraction) > places:
        raise ValueError("precision exceeds schema scale")
    units = int(whole) * 10**places
    units += int(fraction.ljust(places, "0") or "0")
    if sign:
        units = -units
    if not -(1 << 63) <= units <= MAX_INT64:
        raise ValueError("scaled value exceeds int64")
    return units


@dataclass(frozen=True, slots=True)
class Candle1m:
    """One complete observed exchange candle; absent minutes are not candles."""

    open_time_ms: int
    close_time_ms: int
    open_price_units: int
    high_price_units: int
    low_price_units: int
    close_price_units: int
    base_volume_units: int
    quote_volume_units: int
    trade_count: int
    taker_buy_base_units: int
    taker_buy_quote_units: int

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or not 0 <= value <= MAX_INT64:
                raise ValueError(f"invalid nonnegative int64: {field.name}")
        if self.open_time_ms % MINUTE_MS:
            raise ValueError("open timestamp is not minute-aligned")
        if self.close_time_ms != self.open_time_ms + MINUTE_MS - 1:
            raise ValueError("invalid inclusive close timestamp")
        if self.close_time_ms == MAX_INT64:
            raise ValueError("availability timestamp exceeds int64")
        if not (
            0 < self.low_price_units <= self.open_price_units <= self.high_price_units
            and self.low_price_units <= self.close_price_units <= self.high_price_units
        ):
            raise ValueError("invalid OHLC geometry")
        if self.taker_buy_base_units > self.base_volume_units:
            raise ValueError("taker-buy base exceeds total")
        if self.taker_buy_quote_units > self.quote_volume_units:
            raise ValueError("taker-buy quote exceeds total")

    @property
    def available_at_ms(self) -> int:
        """First historical decision boundary at which the candle is complete."""
        return self.close_time_ms + 1
