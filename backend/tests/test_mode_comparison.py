import json
from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.mode_comparison import candidate_wait,compare
from research_poc.engine.primary4 import CombinedCandidate,PrimarySettings
from research_poc.engine.reference15 import Settings,START
from research_poc.engine.primary_export import json_line
from research_poc.engine.reference_artifact import trace_bytes
from research_poc.engine.contracts import CompletedCandle,M15

S=Settings(10)
P=PrimarySettings()

def candidate():
    return {"at_ms":3*M15,"primary":{"cycle":"candidate","leg":1,"candidate_start_ms":M15,
        "candidate":{"close_units":10000},"pullback":{"close_units":9800},
        "candidate_scale":10.,"structural_seen":False,"counter_progress":1},
        "evidence":{"bear":2.,"bull":0.},"event":None}

def sample(n):
    rows=[]
    for i in range(n):
        t=START+i*M15
        c=100000+(i%17)*500
        rows.append(dict(open_time_ms=t,available_at_ms=t+M15,open_price_units=c,
            high_price_units=c+100,low_price_units=c-100,close_price_units=c,
            high_source_ms=t,low_source_ms=t,trade_count=1,is_closed=True,is_complete=True))
    return rows

def reference(rows):
    engine=CombinedCandidate(S,P)
    return [(r["available_at_ms"],json_line(json.loads(trace_bytes(engine.step(
        CompletedCandle.from_row("15m",r)))))) for r in rows]

class ComparisonTests(unittest.TestCase):
    def test_wait_attribution_is_nonexclusive(self):
        self.assertEqual(candidate_wait(candidate(),S,P),
            ("opposite_choch_anchor","macro_depth","directional_evidence","progress_or_bos_support"))

    def test_candidate_creation_not_evaluated_as_confirmation_failure(self):
        tr=candidate()
        tr["primary"]["candidate_start_ms"]=2*M15
        self.assertEqual(candidate_wait(tr,S,P),("candidate_creation_bar",))

    def test_bos_support_does_not_replace_choch(self):
        tr=candidate()
        tr["primary"]["pullback"]["close_units"]=9500
        tr["evidence"]["bear"]=5.
        tr["event"]={"kind":"BOS","direction":-1,"trigger_bar_ms":2*M15}
        self.assertEqual(candidate_wait(tr,S,P),("opposite_choch_anchor",))
        tr["primary"]["structural_seen"]=True
        self.assertEqual(candidate_wait(tr,S,P),("all_gates_met_but_candidate_remains",))

    def test_comparison_exact_selected_trace_and_internal_invariance(self):
        rows=sample(480)
        result=compare(rows,reference(rows),S,P,START,START+480*M15)
        self.assertTrue(result["selected_trace_exact_match"])
        self.assertTrue(result["internal_structure_identical"])
        self.assertEqual(result["modes"]["hybrid"]["rows"],480)
        self.assertEqual(sum(result["modes"]["choch_only"]["cycle_rows"].values()),480)
        self.assertFalse(result["research_accepted"])

    def test_tampered_selected_trace_rejected(self):
        rows=sample(20)
        expected=reference(rows)
        expected[2]=(expected[2][0],"{}")
        with self.assertRaises(ValueError):
            compare(rows,expected,S,P,START,START+20*M15)
