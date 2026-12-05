"""Configured chart inspection does not hide or certify disputed data."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.storage.configured import InspectionHistory
from research_poc.market_data.source_quality import quality_digest


class ConfiguredTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root/"config.json"
        self.report_path = self.root/"report.json"
        self.quality = dict(canonical_fingerprint="parent", disagreement_ranges=[dict(start_ms=0, end_ms=60000)],
                            known_disputed_windows=[], unverified_ranges=[])
        self.data = dict(version=1, dataset_root=str(self.root), canonical_fingerprint="parent",
                         derived_fingerprint="child", aggregation_version=2, status="pending_source_review",
                         quality_report=str(self.report_path), quality_fingerprint=quality_digest(self.quality))
        self.report = {**self.data, "geometry_checks_pass": True, "quality": self.quality}
        self.write()

    def write(self):
        self.data["report_fingerprint"] = quality_digest(self.report)
        self.path.write_text(json.dumps(self.data))
        self.report_path.write_text(json.dumps(self.report))

    @patch("research_poc.storage.configured.HistoryStore")
    def test_query_retains_disputed_rows_and_labels_separately(self, history):
        history.return_value.aggregation_version = 2
        row = dict(open_time_ms=0, close_time_ms=59999, trade_count=0)
        history.return_value.query.return_value = {"rows": [row]}
        page = InspectionHistory(self.path).query("1m")
        self.assertEqual(page["rows"], [row])
        self.assertEqual(page["inspection_metadata"]["annotations"],
                         [dict(open_time_ms=0, source_quality="source_disagreement", has_trades=False)])
        self.assertTrue(page["inspection_metadata"]["retrospective_not_model_features"])

    @patch("research_poc.storage.configured.HistoryStore")
    def test_changed_quality_report_rejected(self, history):
        self.quality["disagreement_ranges"] = []
        self.write()
        with self.assertRaisesRegex(ValueError, "quality evidence fingerprint"):
            InspectionHistory(self.path)
        history.assert_not_called()

    @patch("research_poc.storage.configured.HistoryStore")
    def test_failed_geometry_rejected(self, history):
        self.report["geometry_checks_pass"] = False
        self.write()
        with self.assertRaisesRegex(ValueError, "failed geometry"):
            InspectionHistory(self.path)
        history.assert_not_called()

    @patch("research_poc.storage.configured.HistoryStore")
    def test_report_tampering_detected_before_open(self, history):
        self.report["geometry_checks_pass"] = False
        self.report_path.write_text(json.dumps(self.report))
        with self.assertRaisesRegex(ValueError, "inspection report fingerprint mismatch"):
            InspectionHistory(self.path)
        history.assert_not_called()
