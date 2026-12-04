"""Synthetic source tests: no network or real historical inputs required."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.market_data.sources import HEADER, Source, discover, expected_sources, read_source
from research_poc.market_data.audit import audit_dataset


def row(t=0):
    return [t, "100.01", "101.02", "99.03", "100.04", "1.001", t + 59999,
            "100.12345", 2, "0.001", "0.10001", "0"]


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def make(self, rows, kind="api", header=None, member=None, start=0, end=180000):
        path = "test.json" if kind == "api" else "test.zip"
        source = Source(path, kind, start, end)
        dest = self.root / path
        if kind == "api":
            dest.write_text(json.dumps(rows))
        else:
            lines = [",".join(map(str, r)) for r in rows]
            if header is not None:
                lines.insert(0, ",".join(header))
            with zipfile.ZipFile(dest, "w") as archive:
                archive.writestr(member or "test.csv", "\n".join(lines) + "\n")
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        (self.root / source.checksum_path).write_text(digest + ("  test.zip" if kind == "archive" else "") + "\n")
        return source

    def test_expected_inventory(self):
        sources = expected_sources()
        self.assertEqual(len(sources), 196)
        self.assertEqual(sum(s.kind == "api" for s in sources), 115)
        self.assertEqual(sum(s.kind == "archive" for s in sources), 81)
        self.assertEqual(sources[0].start_ms, 1567965420000)
        self.assertTrue(all(a.end_ms == b.start_ms for a, b in zip(sources, sources[1:])))

    def test_missing_inventory_rejected(self):
        with self.assertRaisesRegex(ValueError, "inventory mismatch"):
            discover(self.root)

    def test_api_and_csv_forms_equivalent(self):
        api = read_source(self.root, self.make([row()]))
        self.assertEqual(api.checksum_authority, "local_recovery")
        for header, fmt in [(None, "csv_headerless"), (HEADER, "csv_headered")]:
            csv = read_source(self.root, self.make([row()], "archive", header))
            self.assertEqual(csv.candles, api.candles)
            self.assertEqual(csv.format, fmt)
            self.assertEqual(csv.checksum_authority, "binance_published")
        self.assertEqual(api.candles[0].high_price_units, 10102)

    def test_checksum_mismatch(self):
        source = self.make([row()])
        (self.root / source.path).write_text("[]")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            read_source(self.root, source)

    def test_checksum_name_mismatch(self):
        source = self.make([row()], "archive")
        side = self.root / source.checksum_path
        side.write_text(side.read_text().replace("test.zip", "other.zip"))
        with self.assertRaisesRegex(ValueError, "filename mismatch"):
            read_source(self.root, source)

    def test_unexpected_zip_member(self):
        with self.assertRaisesRegex(ValueError, "ZIP member"):
            read_source(self.root, self.make([row()], "archive", member="../test.csv"))

    def test_wrong_header(self):
        with self.assertRaises(ValueError):
            read_source(self.root, self.make([row()], "archive", HEADER[::-1]))

    def test_duplicate_and_unordered(self):
        for rows in ([row(), row()], [row(60000), row()]):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "duplicate or unordered"):
                read_source(self.root, self.make(rows))

    def test_outside_period(self):
        with self.assertRaisesRegex(ValueError, "outside source period"):
            read_source(self.root, self.make([row(180000)]))

    def test_bad_row_and_empty(self):
        for rows in ([], [[0]], {"code": -1}, [row()[:1] + [1.01] + row()[2:]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read_source(self.root, self.make(rows))

    def test_gap_report_and_raw_unchanged(self):
        from datetime import datetime, timezone
        source = self.make([row(), row(120000)])
        before = (self.root / source.path).read_bytes()
        with patch("research_poc.market_data.audit.discover", return_value=(source,)), \
             patch("research_poc.market_data.audit.START", datetime(1970, 1, 1, tzinfo=timezone.utc)), \
             patch("research_poc.market_data.audit.END", datetime(1970, 1, 1, 0, 3, tzinfo=timezone.utc)):
            report = audit_dataset(self.root)
        self.assertEqual(report["rows"], 2)
        self.assertEqual(report["gaps"], [{"start_ms": 60000, "end_ms": 120000, "missing": 1}])
        self.assertFalse(report["matches_known_baseline"])
        self.assertEqual((self.root / source.path).read_bytes(), before)
