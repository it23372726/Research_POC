"""Exact aggregation and causality fixtures; no external data required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.core.candles import Candle1m, MAX_INT64, MINUTE_MS
from research_poc.market_data.aggregation import INTERVALS, aggregate_many, bucket_open

M = MINUTE_MS


def candle(i, o=100, h=110, l=90, c=105, volume=3):
    return Candle1m(i * M, (i + 1) * M - 1, o, h, l, c, volume, 10, 2, 1, 4)


def run(rows, cutoff, interval="5m", include_open=False):
    return [r for _, r in aggregate_many(rows, [interval], cutoff_ms=cutoff * M,
                                         include_open=include_open)]


class AggregationTests(unittest.TestCase):
    def test_exact_ohlcv_and_wick_sources(self):
        rows = [candle(0), candle(1, h=120), candle(2, l=80),
                candle(3, h=120, l=80), candle(4, c=101)]
        a, = run(rows, 5)
        self.assertEqual((a.open_price_units, a.high_price_units, a.low_price_units,
                          a.close_price_units), (100, 120, 80, 101))
        self.assertEqual((a.high_source_ms, a.low_source_ms), (M, 2 * M))
        self.assertEqual((a.base_volume_units, a.quote_volume_units, a.trade_count,
                          a.taker_buy_base_units, a.taker_buy_quote_units), (15, 50, 10, 5, 20))
        self.assertEqual((a.open_time_ms, a.close_time_ms, a.available_at_ms), (0, 5*M-1, 5*M))
        self.assertTrue(a.is_complete and a.is_closed)

    def test_missing_leading_and_internal_slots(self):
        a, = run([candle(1), candle(3), candle(4)], 5)
        self.assertEqual((a.first_input_ms, a.last_input_ms), (M, 4*M))
        self.assertEqual((a.observed_count, a.expected_count), (3, 5))
        self.assertTrue(a.is_closed)
        self.assertFalse(a.is_complete)

    def test_empty_bucket_not_fabricated(self):
        rows = run([candle(0), candle(10)], 15)
        self.assertEqual([r.open_time_ms for r in rows], [0, 10*M])
        self.assertTrue(all(not r.is_complete for r in rows))

    def test_open_bucket_and_future_input(self):
        rows = [candle(i) for i in range(10)]
        self.assertEqual(run(rows, 4), [])
        a, = run(rows, 4, include_open=True)
        self.assertEqual(a.observed_count, 4)
        self.assertFalse(a.is_closed or a.is_complete)
        self.assertEqual(a.last_input_ms, 3*M)
        self.assertEqual(a.available_at_ms, 5*M)

    def test_prefix_invariance(self):
        rows = [candle(i, h=110+i) for i in range(20)]
        for cutoff in range(1, 21):
            prefix = run(rows[:cutoff], cutoff, include_open=True)
            with_future = run(rows, cutoff, include_open=True)
            self.assertEqual(prefix, with_future)
            self.assertEqual([r for r in prefix if r.is_closed],
                             [r for r in run(rows, 20) if r.available_at_ms <= cutoff*M])

    def test_week_and_daily_alignment(self):
        monday = 4 * 1440 * M
        self.assertEqual(bucket_open(monday, "1w"), monday)
        self.assertEqual(bucket_open(monday+7*1440*M-1, "1w"), monday)
        self.assertEqual(bucket_open(monday+7*1440*M, "1w"), monday+7*1440*M)
        self.assertEqual(bucket_open(monday-1, "1w"), monday-7*1440*M)
        for tf, n in INTERVALS.items():
            if tf != "1w":
                self.assertEqual(bucket_open(monday+n*M-1, tf), monday)
                self.assertEqual(bucket_open(monday+n*M, tf), monday+n*M)

    def test_multiple_timeframes_match_independent_runs(self):
        rows = [candle(i) for i in range(61)]
        combined = list(aggregate_many(rows, INTERVALS, cutoff_ms=61*M, include_open=True))
        for tf in INTERVALS:
            self.assertEqual([r for name, r in combined if name == tf], run(rows, 61, tf, True))

    def test_duplicate_and_unordered_rejected(self):
        for rows in ([candle(0), candle(0)], [candle(1), candle(0)]):
            with self.assertRaisesRegex(ValueError, "duplicate or unordered"):
                run(rows, 5)

    def test_aggregate_overflow(self):
        with self.assertRaisesRegex(ValueError, "int64"):
            run([candle(0, volume=MAX_INT64), candle(1)], 5)

    def test_invalid_options(self):
        for intervals in ([], ["5m", "5m"], ["7m"]):
            with self.assertRaises(ValueError):
                list(aggregate_many([], intervals, cutoff_ms=0))
        with self.assertRaises(ValueError):
            list(aggregate_many([], ["5m"], cutoff_ms=-1))
