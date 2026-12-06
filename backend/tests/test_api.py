"""API tests with a synthetic inspection service; no private data required."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fastapi.testclient import TestClient
from research_poc.api.app import create_app, wire_row


class InspectionApiTests(unittest.TestCase):
    def setUp(self):
        self.view = Mock()
        self.view.status = "pending_source_review"
        self.view.quality_fingerprint = "quality"
        self.view.store = SimpleNamespace(canonical_parts={"1m": [({"first_ms": 0}, {})]},
            cutoff=300000, canonical_key="parent", derived_key="child", aggregation_version=2)
        self.view.query.return_value = {"rows": [{"open_time_ms": 0, "trade_count": 1,
            "quote_volume_units": 9007199254740993, "is_complete": True}],
            "as_of_ms": 300000, "inspection_metadata": {"annotations": []}}
        self.client = TestClient(create_app(self.view))
        self.params = {"interval": "5m", "start_ms": 0, "end_ms": 300000, "as_of_ms": 300000}

    def test_metadata_does_not_claim_research_acceptance(self):
        body = self.client.get("/api/metadata").json()
        self.assertEqual(body["status"], "pending_source_review")
        self.assertFalse(body["research_accepted"])
        self.assertNotIn("dataset_root", body)

    def test_exact_quantities_and_query_forwarding(self):
        response = self.client.get("/api/candles", params=self.params)
        self.assertEqual(response.status_code, 200)
        row = response.json()["rows"][0]
        self.assertEqual(row["quote_volume_units"], "9007199254740993")
        self.assertEqual(row["trade_count"], "1")
        self.assertTrue(row["is_complete"])
        self.view.query.assert_called_once_with("5m", start_ms=0, end_ms=300000,
            as_of_ms=300000, limit=1500, direction="backward", cursor_ms=None, include_incomplete=True)

    def test_invalid_query_never_reads(self):
        for extra in ({"limit": 5001}, {"interval": "3m"}, {"start_ms": 300000}, {"cursor_ms": 300000}):
            with self.subTest(extra=extra):
                self.assertEqual(self.client.get("/api/candles", params={**self.params, **extra}).status_code, 422)
        self.view.query.assert_not_called()

    def test_corruption_error_does_not_disclose_path(self):
        self.view.query.side_effect = ValueError("/private/local/path")
        response = self.client.get("/api/candles", params=self.params)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("/private", response.text)

    def test_untrusted_host_rejected(self):
        self.assertEqual(self.client.get("/api/metadata", headers={"host": "evil.example"}).status_code, 400)

    def test_unsafe_time_rejected(self):
        with self.assertRaises(ValueError):
            wire_row({"open_time_ms": 2**53})
