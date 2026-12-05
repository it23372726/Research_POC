"""Synthetic geometry diagnostics; no network or storage dependencies."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.market_data.zero_trade_audit import compare_geometry


def row(t, price, trades):
    return dict(open_time_ms=t, trade_count=trades, open_price_units=price,
                high_price_units=price, low_price_units=price, close_price_units=price)


class ZeroTradeAuditTests(unittest.TestCase):
    def test_leading_carry_changes_open_and_high(self):
        result = compare_geometry([row(0, 120, 0), row(60000, 100, 1), row(120000, 90, 1)])
        self.assertEqual(result["differing_fields"], ["open_price_units", "high_price_units", "high_source_ms"])
        self.assertEqual(result["traded"]["open_price_units"], 100)

    def test_all_inactive_has_no_trade_geometry(self):
        result = compare_geometry([row(0, 100, 0), row(60000, 100, 0)])
        self.assertIsNone(result["traded"])
        self.assertEqual(result["traded_count"], 0)

    def test_tie_changes_only_provenance(self):
        result = compare_geometry([row(0, 100, 0), row(60000, 100, 1)])
        self.assertEqual(result["differing_fields"], ["high_source_ms", "low_source_ms"])

    def test_no_change_for_active_minutes(self):
        result = compare_geometry([row(0, 100, 1), row(60000, 110, 1)])
        self.assertEqual(result["differing_fields"], [])

    def test_reject_invalid_order(self):
        for rows in ([], [row(0, 100, 0), row(0, 100, 1)], [row(60000, 100, 1), row(0, 100, 0)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compare_geometry(rows)
