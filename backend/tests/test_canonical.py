"""Storage-independent transaction tests plus actual Parquet round-trip tests."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.core.candles import Candle1m
from research_poc.storage.canonical import (COLUMNS, ParquetCodec, build_dataset,
                                             describe_rows, fingerprint, record)


def candle(t, price=10000):
    return Candle1m(t, t + 59999, price, price, price, price, 0, 0, 0, 0, 0)


class FakeCodec:
    """Test double only; never used by the production CLI."""
    version = "test-only"

    def write(self, path, rows):
        path.write_text(json.dumps(rows))

    def read(self, path):
        return json.loads(path.read_text())


class TransactionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "processed/canonical/1m"
        self.rows = (candle(1577836740000), candle(1577836800000))
        self.codec = FakeCodec()

    def audit(self, root, on_source):
        on_source(SimpleNamespace(candles=self.rows))
        return {"matches_known_baseline": True, "rows": 2, "missing_rows": 0}

    def build(self, audit=None, codec=None):
        with patch("research_poc.storage.canonical.audit_dataset", side_effect=audit or self.audit):
            return build_dataset(self.root, codec or self.codec)

    def test_fingerprint_order_and_content(self):
        self.assertEqual(fingerprint({"a": 1, "b": 2}), fingerprint({"b": 2, "a": 1}))
        self.assertNotEqual(fingerprint({"a": 1}), fingerprint({"a": 2}))
        self.assertNotEqual(describe_rows([record(candle(0))]), describe_rows([record(candle(0, 1))]))

    def test_partition_and_idempotent_rebuild(self):
        first = self.build()
        second = self.build()
        self.assertFalse(first["reused"])
        self.assertTrue(second["reused"])
        self.assertEqual(first["dataset_fingerprint"], second["dataset_fingerprint"])
        self.assertEqual(first["partitions"], 2)
        self.assertEqual(len(list(self.output.iterdir())), 1)
        manifest = json.loads((Path(first["directory"]) / "manifest.json").read_text())
        self.assertEqual([p["file"] for p in manifest["identity"]["partitions"]], ["2019-12.parquet", "2020-01.parquet"])

    def test_failed_audit_does_not_publish(self):
        def bad(root, on_source):
            self.audit(root, on_source)
            return {"matches_known_baseline": False}
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.build(audit=bad)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_corruption_is_detected_without_overwriting(self):
        result = self.build()
        file = Path(result["directory"]) / "2019-12.parquet"
        file.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "byte mismatch"):
            self.build()
        self.assertEqual(file.read_bytes(), b"broken")
        self.assertEqual(len(list(self.output.iterdir())), 1)

    def test_bad_roundtrip_prevents_publication(self):
        class BadCodec(FakeCodec):
            def read(self, path):
                rows = super().read(path)
                rows[0][2] += 1
                return rows
        with self.assertRaisesRegex(ValueError, "round-trip mismatch"):
            self.build(codec=BadCodec())
        self.assertEqual(list(self.output.iterdir()), [])

    def test_reject_nonascending_rows(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            describe_rows([record(self.rows[1]), record(self.rows[0])])


@unittest.skipUnless(importlib.util.find_spec("polars"), "Polars not installed")
class RealParquetTests(unittest.TestCase):
    def test_real_parquet_schema_and_values(self):
        codec = ParquetCodec()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.parquet"
            rows = [record(candle(0)), record(candle(60000))]
            codec.write(path, rows)
            self.assertEqual(codec.read(path), rows)
            self.assertEqual(len(codec.schema), len(COLUMNS))
            self.assertEqual(path.read_bytes()[:4], b"PAR1")
