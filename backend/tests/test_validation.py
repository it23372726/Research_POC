"""Tests for independent verification; no exchange or Parquet required."""
import hashlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.market_data.validation import (ACTIVITY_FIELDS, PRICE_FIELDS, M, compare_references,
                                                 field_hash, minute_rows, reduce_minutes)


def minute(i):
    return dict(open_time_ms=i*M, open_price_units=100, high_price_units=110,
                low_price_units=90, close_price_units=105, base_volume_units=3,
                quote_volume_units=10, trade_count=2, taker_buy_base_units=1,
                taker_buy_quote_units=4)


class Store:
    def __init__(self, minutes, derived):
        self.minutes, self.derived = minutes, derived

    def query(self, tf, **kw):
        source = self.minutes if tf == "1m" else self.derived
        cursor = kw.get("cursor_ms")
        rows = [r for r in source if kw["start_ms"] <= r["open_time_ms"] < kw["end_ms"]
                and (cursor is None or r["open_time_ms"] > cursor)]
        # Artificially small pages exercise pagination on a small fixture.
        limit = 2 if tf == "1m" else kw["limit"]
        more = len(rows) > limit
        rows = rows[:limit]
        return dict(rows=rows, has_more=more, next_cursor_ms=rows[-1]["open_time_ms"] if more else None)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.minutes = [minute(i) for i in range(5)]
        self.derived = reduce_minutes(self.minutes, 0, 5*M)
        self.fixture = dict(version=1, symbol="BTCUSDT", market="usd_m_perpetual", requests=[
            dict(interval="5m", start_ms=0, end_ms=5*M, limit=1, samples=[dict(open_time_ms=0,
                price_sha256=field_hash(self.derived, PRICE_FIELDS),
                activity_sha256=field_hash(self.derived, ACTIVITY_FIELDS))])])

    def test_hash_exact_units(self):
        self.assertEqual(field_hash({"a": 10, "b": 20}, ("a", "b")), hashlib.sha256(b"10,20").hexdigest())
        with self.assertRaises(ValueError):
            field_hash({"a": 1.0}, ("a",))

    def test_reducer_and_wick_ties(self):
        self.assertEqual(self.derived["high_source_ms"], 0)
        self.assertEqual(self.derived["low_source_ms"], 0)
        self.assertEqual(self.derived["base_volume_units"], 15)
        self.assertTrue(self.derived["is_complete"])
        self.assertFalse(reduce_minutes(self.minutes[1:], 0, 5*M)["is_complete"])

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            reduce_minutes([self.minutes[0]]*2, 0, 5*M)

    def test_paging(self):
        self.assertEqual(list(minute_rows(Store(self.minutes, []), 0, 5*M)), self.minutes)

    def test_match(self):
        r = compare_references(Store(self.minutes, [self.derived]), self.fixture)
        self.assertTrue(r["all_match"])
        self.assertEqual(r["samples"], 1)

    def test_mismatch_detected(self):
        row = {**self.derived, "high_price_units": 120}
        r = compare_references(Store(self.minutes, [row]), self.fixture)
        self.assertFalse(r["all_match"])
        self.assertEqual(r["prices_match"], 0)
        self.assertEqual(r["activity_matches"], 1)
        self.assertEqual(r["mismatches"][0]["differing_fields"], ["high_price_units"])

    def test_missing_reference_candle(self):
        r = compare_references(Store(self.minutes, []), self.fixture)
        self.assertFalse(r["all_match"])
        self.assertEqual(r["present"], 0)

    def test_malformed_fixture(self):
        self.fixture["requests"][0]["end_ms"] += M
        with self.assertRaises(ValueError):
            compare_references(Store(self.minutes, [self.derived]), self.fixture)
