from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.primary_audit import boundary_findings
from research_poc.engine.contracts import M15,H4

T=2*H4
SETTINGS={"tick_units":10}
PRIMARY={"break_k":.15}
def point(price,t):
    return {"price_units":price,"origin_ms":t,"source_minute_ms":t,"geometry":"observed_wick"}
def level(price,t,q,provenance):
    return {"point":point(price,t),"qualified_at_ms":q,"provenance":provenance}
def fixture():
    weak=level(12000,0,M15,"qualified_pullback_weak")
    p={"weak":weak,"leg":1,"cycle":"pullback","pullback":{"point":point(10000,M15)},
       "protected":None,"phase":0,"reclaim":None,"direction":0}
    before={"primary":p}
    after={"primary":deepcopy(p),"vol4_before":10.,"primary_event":None}
    row={"at_ms":T,"close_price_units":13000,"low_price_units":9000,
         "high_price_units":13100,"low_source_ms":T-M15,"high_source_ms":T-M15}
    return before,after,row

class AuditTests(unittest.TestCase):
    def test_missed_surviving_target(self):
        b,a,r=fixture()
        self.assertEqual(boundary_findings(b,a,r,SETTINGS,PRIMARY),["surviving_eligible_weak_not_confirmed"])
        a["primary"]["weak"]=None
        self.assertEqual(boundary_findings(b,a,r,SETTINGS,PRIMARY),[])

    def test_valid_bos_and_final_wick(self):
        b,a,r=fixture()
        p=level(9000,T-M15,T,"bos_strong")
        a["primary_event"]={"at_ms":T,"trigger_open_ms":T-H4,"kind":"BOS","direction":1,
                            "broken":b["primary"]["weak"],"promoted":p}
        a["primary"]["protected"]=p
        self.assertEqual(boundary_findings(b,a,r,SETTINGS,PRIMARY),[])
        a["primary_event"]["promoted"]=level(10000,M15,T,"bos_strong")
        self.assertIn("bos_origin_differs_from_pre_final_plus_final_wick",boundary_findings(b,a,r,SETTINGS,PRIMARY))

    def test_new_weak_not_eligible(self):
        b,a,r=fixture()
        b["primary"]["weak"]=None
        self.assertEqual(boundary_findings(b,a,r,SETTINGS,PRIMARY),[])

    def test_no_prior_volatility(self):
        b,a,r=fixture()
        a["vol4_before"]=None
        self.assertEqual(boundary_findings(b,a,r,SETTINGS,PRIMARY),[])
