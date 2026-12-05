"""Regression cases for observed versus trade-aware price geometry."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.core.candles import Candle1m
from research_poc.market_data.aggregation import aggregate_many
from research_poc.market_data.validation import reduce_minutes
from dataclasses import asdict

M = 60000


def minute(i, price, count=0):
    return Candle1m(i*M, (i+1)*M-1, price, price, price, price,
                    count, count, count, 0, 0)


def agg(rows, version=2, cutoff=5):
    return next(aggregate_many(rows, ["5m"], cutoff_ms=cutoff*M,
                               include_open=True, aggregation_version=version))[1]


class TradeGeometryTests(unittest.TestCase):
    def test_v1_preserves_observed_geometry(self):
        rows = [minute(0, 120), minute(1, 100, 1), minute(2, 90, 1), minute(3, 80)]
        a = agg(rows, 1)
        self.assertEqual((a.open_price_units, a.high_price_units, a.low_price_units,
                          a.close_price_units), (120, 120, 80, 80))
        self.assertEqual((a.high_source_ms, a.low_source_ms), (0, 3*M))

    def test_v2_ignores_leading_interior_trailing_carry(self):
        rows = [minute(0, 120), minute(1, 100, 1), minute(2, 150),
                minute(3, 90, 2), minute(4, 80)]
        a = agg(rows)
        self.assertEqual((a.open_price_units, a.high_price_units, a.low_price_units,
                          a.close_price_units), (100, 100, 90, 90))
        self.assertEqual((a.high_source_ms, a.low_source_ms), (M, 3*M))
        self.assertEqual((a.first_input_ms, a.last_input_ms, a.observed_count,
                          a.trade_count, a.base_volume_units), (0, 4*M, 5, 3, 3))
        self.assertTrue(a.is_complete)

    def test_all_inactive_retains_observed_geometry(self):
        rows = [minute(i, 100) for i in range(5)]
        self.assertEqual(agg(rows), agg(rows, 1))
        self.assertEqual(agg(rows).trade_count, 0)

    def test_ties_ignore_carried_price_provenance(self):
        rows = [minute(0, 100), minute(1, 100, 1), minute(2, 100, 1)]
        self.assertEqual((agg(rows).high_source_ms, agg(rows).low_source_ms), (M, M))

    def test_prefix_does_not_leak_first_trade(self):
        rows = [minute(0, 120), minute(1, 120), minute(2, 100, 1)]
        early = agg(rows, cutoff=2)
        self.assertEqual(early, agg(rows[:2], cutoff=2))
        self.assertEqual(early.open_price_units, 120)
        self.assertFalse(early.is_closed)
        self.assertEqual(agg(rows, cutoff=3).open_price_units, 100)

    def test_independent_reducer_matches_both_versions(self):
        rows = [minute(0, 120), minute(1, 100, 1), minute(2, 150),
                minute(3, 90, 2), minute(4, 80)]
        for version in (1, 2):
            reduced = reduce_minutes([asdict(c) for c in rows], 0, 5*M, version)
            self.assertEqual(asdict(agg(rows, version)), reduced)

    def test_unknown_version_rejected(self):
        for version in (0, 3, True):
            with self.assertRaisesRegex(ValueError, "unsupported aggregation"):
                agg([minute(0, 100)], version)
