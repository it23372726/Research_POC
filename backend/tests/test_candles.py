"""Synthetic tests for the exact canonical candle contract."""

from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_poc.core.candles import Candle1m, MAX_INT64, parse_units


class PriceUnitsTests(unittest.TestCase):
    def test_exact_prices_and_volumes(self):
        for raw, scale, expected in [
            ("8285.31", 2, 828531), ("10000.0000", 2, 1000000),
            ("0.001", 3, 1), ("1870101.28004", 5, 187010128004),
            (0, 2, 0), ("-0.01", 2, -1),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(parse_units(raw, scale), expected)

    def test_reject_rounding_and_non_decimal_inputs(self):
        for raw in ("1.001", 1.0, True, "NaN", "Infinity", "1e2", " 1", "1,"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_units(raw, 2)

    def test_int64_boundary(self):
        self.assertEqual(parse_units(MAX_INT64, 0), MAX_INT64)
        with self.assertRaises(ValueError):
            parse_units(MAX_INT64 + 1, 0)

    def test_invalid_scale(self):
        for places in (-1, 19, True, 2.0):
            with self.subTest(places=places), self.assertRaises(ValueError):
                parse_units("1", places)


class CandleTests(unittest.TestCase):
    def setUp(self):
        self.candle = Candle1m(1567965420000, 1567965479999,
                              1000000, 1000000, 1000000, 1000000,
                              1, 1000000, 1, 0, 0)

    def test_availability_boundary(self):
        self.assertEqual(self.candle.available_at_ms, 1567965480000)

    def test_zero_volume_is_valid(self):
        candle = replace(self.candle, base_volume_units=0,
                         quote_volume_units=0, trade_count=0)
        self.assertEqual(candle.base_volume_units, 0)

    def test_bad_geometry_rejected(self):
        for changes in ({"high_price_units": 999999}, {"low_price_units": 0},
                        {"close_price_units": 1000001}, {"open_price_units": 999999}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.candle, **changes)

    def test_invalid_timestamps_rejected(self):
        for changes in ({"open_time_ms": 1567965420001}, {"close_time_ms": 1567965480000}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.candle, **changes)

    def test_invalid_volumes_and_types_rejected(self):
        for changes in ({"base_volume_units": -1}, {"taker_buy_base_units": 2},
                        {"taker_buy_quote_units": 1000001}, {"trade_count": True},
                        {"open_price_units": 1000000.0}, {"quote_volume_units": MAX_INT64 + 1}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.candle, **changes)

    def test_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            self.candle.open_price_units = 1


if __name__ == "__main__":
    unittest.main()
