import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.contracts import CompletedCandle,M15,H4
from research_poc.engine.reference15 import Settings,START
from research_poc.engine.primary4 import CombinedCandidate,PrimarySettings
from research_poc.engine.primary_export import records,build,load,project,BASELINE
from research_poc.engine.reference_artifact import trace_bytes

def rows(n):
    result=[]
    for i in range(n):
        t=START+i*M15
        p=100000+(i%17)*500
        result.append(dict(open_time_ms=t,available_at_ms=t+M15,open_price_units=p,
            high_price_units=p+100,low_price_units=p-100,close_price_units=p,
            base_volume_units=10,quote_volume_units=100,trade_count=1,
            high_source_ms=t,low_source_ms=t,is_complete=True,is_closed=True))
    return result

class ExportTests(unittest.TestCase):
    def test_typed_combined_state(self):
        r=rows(1)[0]
        e=CombinedCandidate(Settings(10))
        tr=json.loads(trace_bytes(e.step(CompletedCandle.from_row("15m",r))))
        s,int_event,pivot,ext_event=records(r,tr)
        self.assertFalse(s["primary_ready"])
        self.assertEqual(s["primary_cycle"],"idle")
        self.assertIsNone(s["primary_protected_price_units"])
        self.assertIsNone(ext_event)
        self.assertEqual(s["at_ms"],START+M15)

    def test_full_parquet_projection_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            config=root/"selection.json"
            data=rows(480)
            end=START+480*M15
            store=SimpleNamespace(canonical_dir=root/"processed/canonical/1m"/"parent",
                canonical_key="parent",derived_key=BASELINE,aggregation_version=2,cutoff=end)
            view=SimpleNamespace(store=store,quality_fingerprint="q")
            def select(store,start,end):
                return iter(r for r in data if start<=r["open_time_ms"]<end)
            with patch("research_poc.engine.primary_export.input_rows",side_effect=select):
                first=build(view,Settings(10),"pine_reference",end,config,primary=PrimarySettings(False))
                second=build(view,Settings(10),"pine_reference",end,config,primary=PrimarySettings(False))
            self.assertEqual(first["totals"]["states"],480)
            self.assertEqual(first["run_fingerprint"],second["run_fingerprint"])
            self.assertTrue(second["reused"])
            artifact=load(view,config)
            self.assertIsNone(project(artifact,START,end,START+M15-1)["snapshot"])
            p=project(artifact,START,end,end)
            self.assertEqual(p["snapshot"]["at_ms"],end)
            self.assertEqual(p["primary_mode"],"choch_only")
            self.assertEqual(sum(e["timeframe"]=="4h" for e in p["events"]),first["totals"]["primary_events"])
            self.assertFalse(p["research_accepted"])
