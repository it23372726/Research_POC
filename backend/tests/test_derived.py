"""Derived storage transaction tests and optional real Parquet round-trip."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.core.candles import Candle1m, MINUTE_MS
from research_poc.market_data.aggregation import aggregate_many
from research_poc.storage.canonical import COLUMNS, describe_rows, file_hash, fingerprint, record
from research_poc.storage.derived import COLUMNS as DERIVED_COLUMNS, DerivedCodec, build_derived


class FakeCodec:
    version = "test-only"

    def write(self, path, rows):
        path.write_text(json.dumps(rows))

    def read(self, path):
        return json.loads(path.read_text())


def candle(t):
    return Candle1m(t, t + MINUTE_MS - 1, 100, 110, 90, 105, 3, 10, 2, 1, 4)


class DerivedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.codec = FakeCodec()
        staging = self.root / "processed/canonical/1m/staging"
        staging.mkdir(parents=True)
        logical, physical = [], []
        boundary = 1577836800000
        for name, times in [("2019-12.parquet", [-5, -4, -2, -1]),
                            ("2020-01.parquet", [0, 1, 2, 3, 4])]:
            rows = [record(candle(boundary + t * MINUTE_MS)) for t in times]
            path = staging / name
            self.codec.write(path, rows)
            logical.append({"file": name, **describe_rows(rows)})
            physical.append({"file": name, "bytes": path.stat().st_size, "sha256": file_hash(path)})
        identity = {"manifest_version": 1, "columns": list(COLUMNS),
                    "row_encoding": "signed int64 big-endian in column order",
                    "audit": {"schema_version": 1, "matches_known_baseline": True, "rows": 9,
                              "first_ms": boundary-5*MINUTE_MS, "last_ms": boundary+4*MINUTE_MS},
                    "partitions": logical}
        self.key = fingerprint(identity)
        manifest = {"dataset_fingerprint": self.key, "identity": identity,
                    "storage": {"format": "parquet", "partitions": physical}}
        (staging / "manifest.json").write_text(json.dumps(manifest))
        self.parent = staging.rename(staging.parent / self.key)
        self.output = self.root / "processed/derived" / self.key

    def build(self):
        return build_derived(self.root, self.key, self.codec, self.codec)

    def test_build_and_repeat(self):
        first, second = self.build(), self.build()
        self.assertFalse(first["reused"])
        self.assertTrue(second["reused"])
        self.assertEqual(first["dataset_fingerprint"], second["dataset_fingerprint"])
        self.assertEqual(first["timeframes"]["5m"]["rows"], 2)
        self.assertEqual(first["timeframes"]["5m"]["complete_rows"], 1)
        self.assertEqual(first["timeframes"]["1w"]["rows"], 1)
        self.assertEqual(first["timeframes"]["1w"]["closed_rows"], 0)
        self.assertTrue(all(s["input_rows"] == 9 for s in first["timeframes"].values()))
        self.assertEqual(len(list(self.output.iterdir())), 1)

    def test_parent_corruption_prevents_publication(self):
        (self.parent / "2020-01.parquet").write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "canonical partition byte mismatch"):
            self.build()
        self.assertEqual(list(self.output.iterdir()), [])

    def test_corrupt_derived_refuses_overwrite(self):
        result = self.build()
        path = Path(result["directory"]) / "5m/2020-01.parquet"
        path.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "published derived byte mismatch"):
            self.build()
        self.assertEqual(path.read_bytes(), b"broken")

    def test_manifest_identity_mismatch(self):
        path = self.parent / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["identity"]["audit"]["rows"] = 10
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            self.build()
        self.assertFalse(self.output.exists())


@unittest.skipUnless(importlib.util.find_spec("polars"), "Polars not installed")
class RealDerivedTests(unittest.TestCase):
    def test_roundtrip(self):
        _, aggregate = next(aggregate_many([candle(0)], ["5m"], cutoff_ms=MINUTE_MS, include_open=True))
        rows = [tuple(getattr(aggregate, name) for name in DERIVED_COLUMNS)]
        codec = DerivedCodec()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.parquet"
            codec.write(path, rows)
            self.assertEqual(codec.read(path), rows)
            self.assertEqual(path.read_bytes()[:4], b"PAR1")
