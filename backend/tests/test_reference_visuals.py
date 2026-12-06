from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.reference_visuals import timeline,as_of,pivot_labels,developing_label
from research_poc.engine.contracts import M15

def row(i,leg=1,phase=0,direction=0,ready=False,**levels):
    r={"at_ms":i*M15,"primary_leg":leg,"primary_phase":phase,
       "primary_direction":direction,"primary_ready":ready}
    for name in ("weak","protected","reclaim"):
        values=levels.get(name,(None,None,None,None))
        for k,v in zip(("price_units","origin_ms","qualified_at_ms","provenance"),values):
            r[f"primary_{name}_{k}"]=v
    return r

class VisualTests(unittest.TestCase):
    def test_retired_line_visible_without_future_lifecycle(self):
        w=(1200,0,2*M15,"qualified_pullback_weak")
        index=timeline([row(1),row(2,weak=w),row(3,weak=w),row(4)],0,4*M15)
        index.update(pivots=[],internal_failed=[])
        self.assertEqual(len(index["lines"]),1)
        self.assertEqual(as_of(index,0,4*M15,M15)["lines"],[])
        a=as_of(index,0,4*M15,3*M15)["lines"][0]
        self.assertTrue(a["active"])
        self.assertEqual(a["end_ms"],3*M15)
        b=as_of(index,0,4*M15,4*M15)["lines"][0]
        self.assertFalse(b["active"])
        self.assertEqual(b["end_ms"],4*M15)

    def test_reclaim_activation_is_not_its_old_qualification(self):
        w=(1200,0,M15,"qualified_pullback_weak")
        index=timeline([row(1,weak=w),row(2,phase=-1,direction=1,leg=-1,reclaim=w)],0,2*M15)
        index.update(pivots=[],internal_failed=[])
        reclaim=next(x for x in index["lines"] if x["role"]=="transition")
        self.assertEqual(reclaim["available_at_ms"],2*M15)
        self.assertEqual(reclaim["qualified_at_ms"],M15)
        self.assertEqual(reclaim["label"],"4H Transition Reclaim High")
        self.assertEqual(len(as_of(index,0,2*M15,M15)["lines"]),1)

    def test_bos_classification_and_failed_choch_restoration(self):
        def e(t,kind,d,price,origin,p,po,prov="bos_strong"):
            return dict(at_ms=t,kind=kind,direction=d,level_price_units=price,origin_ms=origin,
                        promoted_price_units=p,promoted_origin_ms=po,promoted_provenance=prov,
                        provenance="qualified_pullback_weak")
        labels=pivot_labels([e(16*M15,"BOS",1,1200,0,900,M15),
            e(32*M15,"BOS",1,1400,17*M15,1000,18*M15),
            e(48*M15,"Failed CHoCH",1,850,33*M15,1500,34*M15,"failed_choch_reclaim")])
        self.assertEqual([x["label"] for x in labels],
            ["4H H Weak","4H L Strong","4H HH Weak","4H HL Strong","4H HH Strong"])
        index={"lines":[],"pivots":labels,"ready_since_ms":None,"priming_resets":[],"internal_failed":[]}
        self.assertEqual(len(as_of(index,0,48*M15,16*M15-1)["pivots"]),0)
        self.assertEqual(len(as_of(index,0,48*M15,16*M15)["pivots"]),2)

    def test_candidate_geometry_is_label_only(self):
        point=dict(price_units=1000,origin_ms=M15,geometry="observed_wick")
        tr={"at_ms":2*M15,"primary":{"leg":1,"cycle":"recovery","pullback":{"point":point}}}
        label=developing_label(tr)
        self.assertEqual(label["label"],"Candidate Strong Low")
        self.assertIsNone(label["end_ms"])
        tr["primary"]["cycle"]="pullback"
        self.assertIsNone(developing_label(tr))

    def test_discontinuous_state_grid_rejected(self):
        with self.assertRaises(ValueError):
            timeline([row(2)],0,2*M15)
