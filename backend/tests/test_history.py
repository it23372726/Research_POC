"""Synthetic manifest, bounded paging and replay tests."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_poc.storage.history import (CANONICAL_COLUMNS, DERIVED_COLUMNS, INTERVALS,
                                          HistoryStore, ParquetReader, _fingerprint, _hash_file)

M = 60000
BOUNDARY = 1577836800000


def row(t, n=1, complete=True, closed=True):
    data = dict.fromkeys(CANONICAL_COLUMNS, 0)
    data.update(open_time_ms=t, close_time_ms=t+n*M-1, available_at_ms=t+n*M,
                open_price_units=100, high_price_units=110, low_price_units=90, close_price_units=105)
    if n != 1:
        data.update(first_input_ms=t, last_input_ms=t+(n-1)*M,
                    high_source_ms=t, low_source_ms=t, observed_count=n if complete else n-1,
                    expected_count=n, is_closed=closed, is_complete=complete)
    return data


class FakeReader:
    def __init__(self):
        self.paths = []

    def read(self, path, derived, start, end, cutoff, direction, limit, include_incomplete):
        self.paths.append(path.name)
        rows = json.loads(path.read_text())
        result = [r for r in rows if start <= r['open_time_ms'] < end and r['available_at_ms'] <= cutoff
                  and (not derived or (r['is_closed'] and (include_incomplete or r['is_complete'])))]
        return sorted(result, key=lambda r: r['open_time_ms'], reverse=direction == 'backward')[:limit]


def publish(base, groups, identity):
    staging = base / 'staging'
    staging.mkdir(parents=True)
    logical, physical = [], []
    for name, rows in groups:
        path = staging / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(rows))
        logical.append(dict(file=name, first_ms=rows[0]['open_time_ms'],
                            last_ms=rows[-1]['open_time_ms'], rows=len(rows)))
        physical.append(dict(file=name, bytes=path.stat().st_size, sha256=_hash_file(path)))
    identity = {**identity, 'partitions': logical}
    key = _fingerprint(identity)
    (staging/'manifest.json').write_text(json.dumps(dict(dataset_fingerprint=key, identity=identity,
                                                        storage=dict(format='parquet', partitions=physical))))
    directory = staging.rename(base/key)
    return key, directory


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.reader = FakeReader()
        self.start, self.end = BOUNDARY-15*M, BOUNDARY+30*M
        self.canonical, self.parent = publish(self.root/'processed/canonical/1m', [
            ('2019-12.parquet', [row(BOUNDARY-2*M), row(BOUNDARY-M)]),
            ('2020-01.parquet', [row(BOUNDARY+i*M) for i in range(30)])],
            dict(manifest_version=1, columns=list(CANONICAL_COLUMNS), audit=dict(
                schema_version=1, matches_known_baseline=True, last_ms=self.end-M)))
        groups = []
        for tf, n in INTERVALS.items():
            if tf == '15m':
                groups.extend([(tf+'/2019-12.parquet', [row(BOUNDARY-15*M, n, False)]),
                               (tf+'/2020-01.parquet', [row(BOUNDARY, n), row(BOUNDARY+15*M, n)])])
            elif tf == '1w':
                groups.append((tf+'/2019-12.parquet', [row(BOUNDARY-2*1440*M, n, False, False)]))
            else:
                groups.append((tf+'/2020-01.parquet', [row(BOUNDARY, n, False, n <= 30)]))
        self.derived, self.child = publish(self.root/'processed/derived'/self.canonical, groups,
            dict(aggregation_version=1, intervals=INTERVALS, columns=list(DERIVED_COLUMNS),
                 parent_fingerprint=self.canonical, cutoff_ms=self.end))
        self.store = HistoryStore(self.root, self.canonical, self.derived, self.reader)

    def q(self, tf='1m', **kw):
        opts = dict(start_ms=self.start, end_ms=self.end, as_of_ms=self.end, limit=5)
        opts.update(kw)
        return self.store.query(tf, **opts)

    def times(self, result):
        return [r['open_time_ms'] for r in result['rows']]

    def test_backward_pages_no_overlap(self):
        first = self.q()
        second = self.q(cursor_ms=first['next_cursor_ms'])
        self.assertEqual(self.times(first), [BOUNDARY+i*M for i in range(25,30)])
        self.assertEqual(self.times(second), [BOUNDARY+i*M for i in range(20,25)])
        self.assertTrue(first['has_more'])
        self.assertEqual(first['partitions_read'], 1)

    def test_forward_cross_month(self):
        first = self.q(direction='forward', limit=3)
        self.assertEqual(self.times(first), [BOUNDARY-2*M, BOUNDARY-M, BOUNDARY])
        self.assertEqual(first['partitions_read'], 2)
        second = self.q(direction='forward', limit=3, cursor_ms=first['next_cursor_ms'])
        self.assertEqual(self.times(second), [BOUNDARY+i*M for i in range(1,4)])

    def test_exact_availability_boundary(self):
        before = self.q('15m', as_of_ms=BOUNDARY+15*M-1)
        at = self.q('15m', as_of_ms=BOUNDARY+15*M)
        self.assertEqual(before['rows'], [])
        self.assertEqual(self.times(at), [BOUNDARY])
        self.assertFalse(at['has_more'])

    def test_closed_incomplete_opt_in(self):
        a = self.q('15m', include_incomplete=True, as_of_ms=BOUNDARY)
        self.assertEqual(self.times(a), [BOUNDARY-15*M])
        self.assertFalse(a['rows'][0]['is_complete'])
        self.assertEqual(self.q('15m', as_of_ms=BOUNDARY)['rows'], [])

    def test_unclosed_week_never_returned(self):
        self.assertEqual(self.q('1w', start_ms=BOUNDARY-7*1440*M, as_of_ms=self.end+7*1440*M,
                                include_incomplete=True)['rows'], [])

    def test_canonical_normalization_and_cutoff(self):
        r = self.q(as_of_ms=BOUNDARY, limit=5)
        self.assertEqual(self.times(r), [BOUNDARY-2*M, BOUNDARY-M])
        self.assertTrue(all(x['is_complete'] and x['high_source_ms']==x['open_time_ms'] for x in r['rows']))
        self.assertEqual(self.q(as_of_ms=self.end+M)['as_of_ms'], self.end)

    def test_empty_range_after_cutoff_reads_nothing(self):
        a = self.q(start_ms=BOUNDARY, as_of_ms=BOUNDARY)
        self.assertEqual(a['rows'], [])
        self.assertEqual(a['partitions_read'], 0)

    def test_corruption_on_selected_partition(self):
        (self.parent/'2020-01.parquet').write_text('broken')
        with self.assertRaisesRegex(ValueError, 'partition byte mismatch'):
            self.q()

    def test_invalid_arguments(self):
        for opts in (dict(limit=0), dict(limit=5001), dict(direction='random'), dict(cursor_ms=self.end),
                     dict(start_ms=self.end), dict(as_of_ms=True)):
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                self.q(**opts)
        with self.assertRaises(ValueError):
            self.q('2m')

    def test_missing_derived_selection(self):
        store = HistoryStore(self.root, self.canonical, reader=self.reader)
        with self.assertRaisesRegex(ValueError, 'fingerprint required'):
            store.query('15m', start_ms=self.start, end_ms=self.end, as_of_ms=self.end)

    def test_tampered_identity(self):
        path = self.child/'manifest.json'
        data = json.loads(path.read_text())
        data['identity']['cutoff_ms'] += M
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            HistoryStore(self.root, self.canonical, self.derived)


@unittest.skipUnless(importlib.util.find_spec('polars'), 'Polars not installed')
class RealParquetQueryTests(unittest.TestCase):
    def test_predicate_and_limit(self):
        import polars as pl
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'sample.parquet'
            rows = [row(i*15*M, 15, complete=(i != 1)) for i in range(4)]
            schema = {name: pl.Boolean if name in ('is_closed', 'is_complete') else pl.Int64
                      for name in DERIVED_COLUMNS}
            pl.DataFrame(rows, schema=schema).write_parquet(path)
            reader = ParquetReader()
            result = reader.read(path, True, 0, 60*M, 45*M, 'backward', 2, False)
            self.assertEqual([r['open_time_ms'] for r in result], [30*M, 0])
