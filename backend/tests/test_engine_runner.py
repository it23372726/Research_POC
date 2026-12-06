import unittest
from pathlib import Path
import sys
from dataclasses import asdict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.contracts import M15, H4, CompletedCandle, DecisionBatch
from research_poc.engine.runner import coordinate, run_engine
from research_poc.engine.artifacts import project


def row(t, width=M15, price=100, complete=True, trades=1):
    return dict(open_time_ms=t, available_at_ms=t+width, open_price_units=price,
                high_price_units=price+1, low_price_units=price-1, close_price_units=price,
                high_source_ms=t, low_source_ms=t, trade_count=trades, is_complete=complete, is_closed=True)


class RunnerTests(unittest.TestCase):
    def test_context_only_at_completed_boundary(self):
        rows = [row(t) for t in range(0,H4,M15)]
        batches = list(coordinate(0,H4,rows,[row(0,H4)]))
        self.assertEqual(len(batches),16)
        self.assertTrue(all(b.context is None and not b.context_due for b in batches[:-1]))
        self.assertTrue(batches[-1].context_due)
        self.assertEqual(batches[-1].context.available_at_ms,H4)

    def test_prefix_invariance_both_engines(self):
        rows = [row(i*M15,price=100+i*2) for i in range(32)]
        context = [row(0,H4),row(H4,H4,120)]
        for engine in ("diagnostic-range","diagnostic-close"):
            with self.subTest(engine=engine):
                full = run_engine(engine,0,2*H4,rows,context)
                prefix = run_engine(engine,0,H4,rows[:16],context[:1])
                self.assertEqual(prefix["events"],[e for e in full["events"] if e["confirmed_at_ms"]<=H4])
                self.assertEqual(prefix["snapshots"],full["snapshots"][:16])

    def test_missing_incomplete_and_inactive_reset(self):
        for bad in (None,row(M15,complete=False),row(M15,trades=0)):
            rows = [row(0),*([bad] if bad else []),row(2*M15,price=120)]
            result = run_engine("diagnostic-range",0,3*M15,rows,[])
            self.assertEqual(result["events"],[])
            self.assertEqual(result["snapshots"][1]["decision_state"],"unavailable")
            self.assertEqual(result["snapshots"][2]["decision_state"],"ready")

    def test_event_uses_prior_wick_and_confirmation(self):
        result = run_engine("diagnostic-range",0,2*M15,[row(0),row(M15,price=120)],[])
        event = result["events"][0]
        self.assertEqual((event["origin_ms"],event["qualified_at_ms"],event["confirmed_at_ms"]),(0,M15,2*M15))
        self.assertEqual(event["level_price_units"],101)

    def test_developing_or_unordered_rejected(self):
        with self.assertRaises(ValueError):
            list(coordinate(0,M15,[{**row(0),"is_closed":False}],[]))
        with self.assertRaises(ValueError):
            list(coordinate(0,2*M15,[row(M15),row(0)],[]))

    def test_projection_never_exposes_future_events_or_state(self):
        run=run_engine("diagnostic-range",0,2*M15,[row(0),row(M15,price=120)],[])
        report=dict(start_ms=0,end_ms=2*M15,canonical_fingerprint="p",derived_fingerprint="d",
                    quality_fingerprint="q",runs={"diagnostic-range":run})
        before=project(("key",report),"diagnostic-range",0,2*M15,2*M15-1)
        self.assertEqual(before["events"],[])
        self.assertEqual(before["snapshot"]["at_ms"],M15)
        after=project(("key",report),"diagnostic-range",0,2*M15,2*M15)
        self.assertEqual(len(after["events"]),1)
        self.assertEqual(after["events"][0]["level_price_units"],"101")
        self.assertFalse(project(("key",report),"diagnostic-range",0,2*M15,3*M15)["in_range"])
