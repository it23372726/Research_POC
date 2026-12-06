import unittest
from pathlib import Path
import sys
from types import SimpleNamespace
from dataclasses import asdict

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.core.candles import Candle1m
from research_poc.market_data.replay import developing_at

M=60000

def minute(i,p,trades=1):
    c=Candle1m(i*M,(i+1)*M-1,p,p,p,p,trades,trades,trades,0,0)
    return {**asdict(c),"available_at_ms":c.available_at_ms}

class View:
    store=SimpleNamespace(cutoff=30*M,canonical_key="p",derived_key="d",aggregation_version=2)
    quality_fingerprint="q"
    def __init__(self,rows): self.rows=rows
    def query(self,tf,**kw):
        cursor=kw["cursor_ms"]
        rows=[r for r in self.rows if kw["start_ms"]<=r["open_time_ms"]<kw["end_ms"]
              and r["available_at_ms"]<=kw["as_of_ms"] and (cursor is None or r["open_time_ms"]>cursor)]
        more=len(rows)>2
        rows=rows[:2]
        return dict(rows=rows,has_more=more,next_cursor_ms=rows[-1]["open_time_ms"] if more else None,
                    inspection_metadata={"annotations":[{"source_quality":"not_flagged"} for r in rows]})

class DevelopingTests(unittest.TestCase):
    def test_exact_boundary_no_partial(self):
        self.assertIsNone(developing_at(View([]),"15m",15*M)["developing"])
        self.assertIsNone(developing_at(View([]),"1m",M)["developing"])

    def test_only_available_minutes_and_v2_trade_geometry(self):
        rows=[minute(0,200,0),minute(1,100),minute(2,120),minute(3,999)]
        result=developing_at(View(rows),"15m",3*M)["developing"]
        self.assertEqual(result["row"]["high_price_units"],120)
        self.assertEqual(result["row"]["open_price_units"],100)
        self.assertEqual(result["row"]["available_at_ms"],15*M)
        self.assertEqual(result["observed_through_ms"],3*M)
        self.assertTrue(result["prefix_complete"])
        self.assertFalse(result["row"]["is_closed"])
        self.assertFalse(result["row"]["is_complete"])

    def test_missing_minute_not_fabricated(self):
        result=developing_at(View([minute(0,100),minute(2,120)]),"15m",3*M)["developing"]
        self.assertEqual(result["row"]["observed_count"],2)
        self.assertEqual(result["elapsed_expected_count"],3)
        self.assertFalse(result["prefix_complete"])

    def test_no_observation_no_candle(self):
        self.assertIsNone(developing_at(View([]),"15m",3*M)["developing"])
