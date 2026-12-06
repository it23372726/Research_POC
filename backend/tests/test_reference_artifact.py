from pathlib import Path
import sys
import unittest
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.reference15 import START,Settings
from research_poc.engine.reference_artifact import trace,trace_bytes,project,ENGINE_ID
from research_poc.engine.contracts import M15

def rows(n):
    return [dict(open_time_ms=START+i*M15,available_at_ms=START+(i+1)*M15,
                 open_price_units=10000+i,close_price_units=10000+i,high_price_units=10010+i,
                 low_price_units=9990+i,high_source_ms=START+i*M15,low_source_ms=START+i*M15,
                 trade_count=1,is_complete=True,is_closed=True) for i in range(n)]

class ReferenceArtifactTests(unittest.TestCase):
    def test_trace_requires_end_and_prefix(self):
        full=trace(rows(40),Settings(10),START+40*M15)
        self.assertEqual(trace(rows(20),Settings(10),START+20*M15),full[:20])
        with self.assertRaises(ValueError):
            trace(rows(20),Settings(10),START+21*M15)

    def test_projection_does_not_reveal_future(self):
        trace_rows=json.loads(trace_bytes(trace(rows(40),Settings(10),START+40*M15)))
        report=dict(start_ms=START,end_ms=START+40*M15,canonical_fingerprint="p",derived_fingerprint="d",
                    quality_fingerprint="q",settings={"tick_units":10},trace=trace_rows)
        p=project(("key",report),START,START+40*M15,START+M15-1)
        self.assertIsNone(p["snapshot"])
        self.assertFalse(p["diagnostic_only"])
        self.assertFalse(p["reference_parity_verified"])
        p=project(("key",report),START,START+40*M15,START+M15)
        self.assertEqual(p["snapshot"]["at_ms"],START+M15)
        self.assertEqual(p["engine_id"],ENGINE_ID)
        p=project(("key",report),START,START+40*M15,START+41*M15)
        self.assertFalse(p["in_range"])
        self.assertIsNone(p["snapshot"])

    def test_event_line_qualification_and_promoted_provenance(self):
        p=dict(side=1,close_units=100,wick=dict(units=120,bar_ms=START,minute_ms=START+60000),
               qualified_bar_ms=START+M15,provenance="weak")
        strong=dict(side=-1,close_units=95,wick=dict(units=90,bar_ms=START+M15,minute_ms=START+M15),
                    qualified_bar_ms=START+2*M15,provenance="bos_strong")
        e=dict(kind="BOS",direction=1,broken=p,promoted=strong,trigger_bar_ms=START+2*M15,transition_anchor_ms=None)
        tr=json.loads(trace_bytes(trace(rows(3),Settings(10),START+3*M15)))
        tr[2]["event"]=e
        tr[2]["protected"]={"-1":strong}
        report=dict(start_ms=START,end_ms=START+3*M15,canonical_fingerprint="p",derived_fingerprint="d",
                    quality_fingerprint="q",settings={"tick_units":10},trace=tr)
        self.assertEqual(project(("key",report),START,START+3*M15,START+3*M15-1)["events"],[])
        event=project(("key",report),START,START+3*M15,START+3*M15)["events"][0]
        self.assertEqual(event["kind"],"BOS")
        self.assertEqual(event["source_minute_ms"],START+60000)
        self.assertEqual(event["promoted"]["price_units"],"90")
        self.assertEqual(event["promoted"]["qualified_at_ms"],START+3*M15)
