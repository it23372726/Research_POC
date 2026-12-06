"""Candidate export contract and real Parquet roundtrip on the target runtime."""
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.contracts import M15,H4
from research_poc.engine.reference15 import Reference15, Settings, START
from research_poc.engine.history_export import (
    FULL_START, BASELINE, records, digest_rows, build, load, project, input_rows,
)
from research_poc.engine.reference_artifact import trace_bytes
from research_poc.engine.contracts import CompletedCandle


def rows(start,n):
    result=[]
    for i in range(n):
        t=start+i*M15
        p=100000+(i%13)*3000
        result.append(dict(open_time_ms=t,available_at_ms=t+M15,open_price_units=p,
            high_price_units=p+100,low_price_units=p-100,close_price_units=p,
            base_volume_units=10,quote_volume_units=100,trade_count=1,
            high_source_ms=t,low_source_ms=t,is_complete=True,is_closed=True))
    return result


class ExportTests(unittest.TestCase):
    def test_initialization_profiles_do_not_change_reference_default(self):
        a=Reference15(Settings(10))
        b=Reference15(Settings(10),start_ms=START)
        r=CompletedCandle.from_row("15m",rows(START,1)[0])
        self.assertEqual(a.step(r),b.step(r))
        self.assertEqual(FULL_START%H4,0)
        with self.assertRaises(ValueError):
            Reference15(Settings(10),start_ms=FULL_START+M15)

    def test_full_profile_no_state_before_start(self):
        e=Reference15(Settings(10),start_ms=FULL_START)
        with self.assertRaises(ValueError):
            e.step(CompletedCandle.from_row("15m",rows(FULL_START-M15,1)[0]))

    def test_typed_record_and_no_future_fields(self):
        r=rows(START,1)[0]
        tr=json.loads(trace_bytes(Reference15(Settings(10)).step(CompletedCandle.from_row("15m",r))))
        s,e,p=records(r,tr)
        self.assertEqual(s["at_ms"],START+M15)
        self.assertEqual(s["close_price_units"],r["close_price_units"])
        self.assertIsNone(s["strong_low_price_units"])
        self.assertIsNone(e)
        self.assertIsNone(p)
        self.assertFalse(s["ready"])
        self.assertEqual(digest_rows([s]),digest_rows([dict(reversed(list(s.items())))]))
        with self.assertRaises(ValueError):
            records(r,{**tr,"at_ms":START+2*M15})

    def test_paging_preserves_order(self):
        data=rows(START,3)
        class Store:
            def query(self,tf,**kw):
                remaining=[r for r in data if kw["cursor_ms"] is None or r["open_time_ms"]>kw["cursor_ms"]]
                page=remaining[:2]
                return dict(rows=page,has_more=len(remaining)>2,
                            next_cursor_ms=page[-1]["open_time_ms"] if len(remaining)>2 else None)
        self.assertEqual(list(input_rows(Store(),START,START+3*M15)),data)


class RealExportTests(unittest.TestCase):
    def test_export_roundtrip_reuse_and_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            config=root/"selection.json"
            start=START
            end=start+200*M15
            data=rows(start,200)
            store=SimpleNamespace(canonical_dir=root/"processed/canonical/1m"/"parent",
                canonical_key="parent",derived_key=BASELINE,aggregation_version=2,cutoff=end)
            view=SimpleNamespace(store=store,quality_fingerprint="q")
            with patch("research_poc.engine.history_export.input_rows",side_effect=lambda store,start,end: iter(r for r in data if start<=r['open_time_ms']<end)):
                first=build(view,Settings(10),"pine_reference",end,config)
            self.assertEqual(first["totals"]["states"],200)
            self.assertFalse(first["reused"])
            with patch("research_poc.engine.history_export.input_rows",side_effect=lambda store,start,end: iter(r for r in data if start<=r['open_time_ms']<end)):
                second=build(view,Settings(10),"pine_reference",end,config)
            self.assertTrue(second["reused"])
            self.assertEqual(first["run_fingerprint"],second["run_fingerprint"])
            artifact=load(view,config)
            before=project(artifact,start,end,start+M15-1)
            self.assertIsNone(before["snapshot"])
            final=project(artifact,start,end,end)
            self.assertEqual(final["snapshot"]["at_ms"],end)
            self.assertEqual(final["initialization_profile"],"pine_reference")
            self.assertEqual(len(final["events"]),first["totals"]["events"])
            self.assertFalse(final["research_accepted"])
            self.assertFalse(project(artifact,start,end,end+M15)["in_range"])
            # The chart must reject a changed physical partition.
            state=next(p for p in artifact[1]["storage"]["partitions"] if p["table"]=="states")
            path=artifact[0]/state["file"]
            path.write_bytes(path.read_bytes()+b"x")
            with self.assertRaises(ValueError):
                project(artifact,start,end,start+M15)
