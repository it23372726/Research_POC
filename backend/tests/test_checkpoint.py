"""Tests of batch verification helpers and source-quality classification."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.market_data.checkpoint import atomic_json, checkpoint, direct_groups, group_hash, selection
from research_poc.market_data.source_crosscheck import FIELDS
from research_poc.market_data.source_quality import candidate_window, compare, quality_digest, query_quality, ranges
from research_poc.market_data.validation import reduce_minutes


class CheckpointTests(unittest.TestCase):
    def test_ranges_are_half_open_and_deduplicated(self):
        self.assertEqual(ranges([120000, 0, 60000, 60000, 300000]),
            [{"start_ms": 0, "end_ms": 180000, "minutes": 3},
             {"start_ms": 300000, "end_ms": 360000, "minutes": 1}])

    def test_source_differences_preserved(self):
        a = dict.fromkeys(FIELDS, 0)
        b = {**a, "trade_count": 1}
        self.assertEqual(compare([a], [a]), [])
        self.assertEqual(compare([a], [b])[0]["remote"]["trade_count"], 1)
        self.assertIsNone(compare([a], [])[0]["remote"])
        with self.assertRaises(ValueError):
            compare([a, a], [a])

    def test_quality_overlap_and_priority(self):
        q = dict(disagreement_ranges=[dict(start_ms=60, end_ms=120)],
                 known_disputed_windows=[], unverified_ranges=[dict(start_ms=30, end_ms=70)])
        self.assertEqual(query_quality(dict(open_time_ms=0, close_time_ms=29), q), "not_flagged")
        self.assertEqual(query_quality(dict(open_time_ms=30, close_time_ms=59), q), "unverified_source_window")
        self.assertEqual(query_quality(dict(open_time_ms=30, close_time_ms=89), q), "source_disagreement")
        self.assertEqual(query_quality(dict(open_time_ms=120, close_time_ms=150), q), "not_flagged")

    def test_quality_hash_is_order_independent(self):
        self.assertEqual(quality_digest({"a": 1, "b": 2}), quality_digest({"b": 2, "a": 1}))
        self.assertNotEqual(quality_digest({"a": 1}), quality_digest({"a": 2}))

    def test_direct_reference_group_checks(self):
        row = {**dict.fromkeys(FIELDS, 0), "is_complete": True}
        class Store:
            def query(self, *a, **kw):
                return {"rows": [row]}
        fixture = {"version": 1, "groups": [["5m", 0, 300000, 1, group_hash([row])]]}
        self.assertTrue(direct_groups(Store(), fixture)["all_match"])
        row["trade_count"] = 1
        self.assertFalse(direct_groups(Store(), fixture)["all_match"])

    def test_config_selection_and_atomic_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "config/dataset.local.json"
            atomic_json(config, {"version": 1, "dataset_root": str(root),
                                 "canonical_fingerprint": "abc"})
            self.assertEqual(selection(config, None, None), (root.resolve(), "abc"))
            self.assertEqual(selection(config, root, "def"), (root.resolve(), "def"))
            with self.assertRaises(ValueError):
                selection(config, root, None)
            atomic_json(config, {"version": 2})
            with self.assertRaises(ValueError):
                selection(config, None, None)

    def test_candidate_window_requires_agreement_across_both_intervals(self):
        def minute(i, count):
            return dict(open_time_ms=i*60000, close_time_ms=(i+1)*60000-1,
                        open_price_units=100, high_price_units=100, low_price_units=100,
                        close_price_units=100, base_volume_units=count, quote_volume_units=count,
                        trade_count=count, taker_buy_base_units=0, taker_buy_quote_units=0)
        remote = [minute(i, 1) for i in range(240)]
        local = [minute(i, 0 if i < 15 else 1) for i in range(240)]
        end = 240*60000
        official = {tf: [reduce_minutes(remote[i:i+n], i*60000, (i+n)*60000)
                         for i in range(0, 240, n)]
                    for tf, n in (("15m", 15), ("4h", 240))}
        result = candidate_window(0, end, local, remote, official)
        self.assertEqual(result["classification"], "remote_only_consistent")
        official["4h"][0]["trade_count"] = 999
        self.assertEqual(candidate_window(0, end, local, remote, official)["classification"],
                         "neither_consistent")

    def test_batch_preserves_selected_config_on_failed_geometry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root/"config/dataset.local.json"
            with patch("research_poc.market_data.checkpoint.build_derived") as build, \
                 patch("research_poc.market_data.checkpoint.HistoryStore") as history, \
                 patch("research_poc.market_data.checkpoint.full_integrity") as integrity, \
                 patch("research_poc.market_data.checkpoint.compare_references") as refs, \
                 patch("research_poc.market_data.checkpoint.direct_groups") as direct, \
                 patch("research_poc.market_data.checkpoint.benchmark", return_value=[]):
                build.side_effect = [
                    {"dataset_fingerprint": "test-v2", "reused": False},
                    {"dataset_fingerprint": "test-v2", "reused": True},
                    {"dataset_fingerprint": "test-v2", "reused": True},
                    {"dataset_fingerprint": "test-v2", "reused": True},
                ]
                history.return_value.aggregation_version = 2
                integrity.return_value = {"canonical_partitions_verified": 85,
                                          "derived_partitions_verified": 680}
                refs.return_value = {"all_match": True}
                direct.return_value = {"all_match": True}
                result = checkpoint(root, "test-parent", config, skip_network=True)
                self.assertEqual(result["status"], "pending_source_review")
                self.assertTrue(result["config_written"])
                saved = config.read_bytes()
                evidence = Path(json.loads(saved)["quality_report"])
                before = evidence.read_bytes()
                refs.return_value = {"all_match": False}
                result = checkpoint(root, "test-parent", config, skip_network=True)
                self.assertEqual(result["status"], "blocked_geometry_validation")
                self.assertFalse(result["config_written"])
                self.assertEqual(config.read_bytes(), saved)
                self.assertEqual(evidence.read_bytes(), before)
