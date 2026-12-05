"""Regression tests for the cross-check UTC alignment and strict response bounds."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.market_data.source_crosscheck import aligned_window, api_rows, CASES, M, WIDTHS


def kline(t, width):
    return [t, "100.00", "100.00", "100.00", "100.00", "0", t+width-1,
            "0", 0, "0", "0", "0"]


class CrosscheckTests(unittest.TestCase):
    def test_august_window_expanded(self):
        start = 1756448100000
        self.assertEqual(aligned_window(start, start+30*M, ("5m", "15m", "30m")),
                         (start-15*M, start+45*M))

    def test_all_cases_aligned(self):
        for label, start, count, intervals in CASES:
            with self.subTest(case=label):
                end = start + count*M
                a, b = aligned_window(start, end, intervals)
                self.assertLessEqual(a, start)
                self.assertGreaterEqual(b, end)
                for tf in intervals:
                    width = WIDTHS[tf]*M
                    self.assertEqual(a % width, 0)
                    self.assertEqual(b % width, 0)
                self.assertLessEqual((b-a)//M, 1500)

    def test_invalid_window(self):
        for start, end, intervals in [(0, 0, ("5m",)), (0, M, ()), (0, M, ("7m",))]:
            with self.subTest(intervals=intervals), self.assertRaises(ValueError):
                aligned_window(start, end, intervals)

    @patch("research_poc.market_data.source_crosscheck.fetch")
    def test_unaligned_request_rejected_before_network(self, fetch):
        with self.assertRaisesRegex(ValueError, "unaligned Binance request: 30m"):
            api_rows("30m", 15*M, 45*M)
        fetch.assert_not_called()

    @patch("research_poc.market_data.source_crosscheck.fetch")
    def test_aligned_response_and_query_bounds(self, fetch):
        width = 30*M
        fetch.return_value = json.dumps([kline(0, width), kline(width, width)]).encode()
        rows, digest = api_rows("30m", 0, 2*width)
        self.assertEqual([r["open_time_ms"] for r in rows], [0, width])
        self.assertEqual(len(digest), 64)
        query = parse_qs(urlparse(fetch.call_args.args[0]).query)
        self.assertEqual(query["startTime"], ["0"])
        self.assertEqual(query["endTime"], [str(2*width-1)])
        self.assertEqual(query["limit"], ["2"])

    @patch("research_poc.market_data.source_crosscheck.fetch")
    def test_missing_row_is_preserved_as_missing(self, fetch):
        width = 30*M
        fetch.return_value = json.dumps([kline(width, width)]).encode()
        rows, _ = api_rows("30m", 0, 2*width)
        self.assertEqual([r["open_time_ms"] for r in rows], [width])

    @patch("research_poc.market_data.source_crosscheck.fetch")
    def test_bad_response_reports_interval_and_bounds(self, fetch):
        width = 30*M
        fetch.return_value = json.dumps([kline(M, width)]).encode()
        with self.assertRaisesRegex(ValueError, r"30m .*open=60000"):
            api_rows("30m", 0, 2*width)
        fetch.return_value = json.dumps([kline(0, width-1)]).encode()
        with self.assertRaisesRegex(ValueError, "unexpected Binance response time bounds"):
            api_rows("30m", 0, 2*width)

    @patch("research_poc.market_data.source_crosscheck.fetch")
    def test_duplicate_rows_rejected(self, fetch):
        width = 30*M
        fetch.return_value = json.dumps([kline(0, width)]*2).encode()
        with self.assertRaisesRegex(ValueError, "duplicate or unordered"):
            api_rows("30m", 0, 2*width)
