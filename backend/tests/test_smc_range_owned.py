import unittest
from dataclasses import replace
from types import SimpleNamespace

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external import ExternalStructure
from research_poc.smc.external_study import ExternalStudy
from research_poc.smc.range_owned import RangeOwnedStudy,ChildStructure
from research_poc.smc.range_owned_workspace import RangeSeries,RangeIndex
from test_smc_nested_cycles import bars,swing
import test_smc_adaptive_legs as fixture_module


class StubParent:
    def __init__(self,rows):
        self.rows=iter(rows)
    def update(self,bar):
        return next(self.rows)


def state(strong,weak,segment=1):
    return {"segment":segment,"direction":"bullish","phase":"confirmed",
            "strong":strong,"weak":weak,"impulse":None,"pullback":None,
            "correction":None,"weak_evidence":None,"diagnostics":()}


def level(b,side,at):
    return {"side":side,"price_units":getattr(b,side+"_units"),
            "origin_ms":b.open_ms,"source_minute_ms":getattr(b,side+"_source_ms"),
            "qualified_at_ms":at,"swing_available_at_ms":None,"established_by":"parent"}


class RangeOwnedTests(unittest.TestCase):
    def test_activation_is_causal_and_parent_exit_ends_child(self):
        bs=bars([(130,90,110),(160,100,150),(145,110,120),
                 (135,115,125),(140,113,130),(145,110,140),(170,120,165)])
        s=level(bs[0],"low",bs[1].available_at_ms)
        w=level(bs[1],"high",bs[2].available_at_ms)
        ready=state(s,w)
        m=RangeOwnedStudy("4h")
        m.parent=StubParent([((),(),state(None,None)),((),(),state(s,None)),
             ((),(),ready),((swing(bs,1,"high",3,1),),(),ready),
             ((),(),ready),((),(),ready),((),(),state(s,None))])
        rows=[m.update(b)[3] for b in bs]
        self.assertIsNone(rows[1]["range_id"])
        self.assertIsNotNone(rows[2]["range_id"])
        self.assertIsNone(rows[2]["child"])
        self.assertEqual(rows[3]["child_started_ms"],bs[3].open_ms)
        self.assertEqual(rows[3]["child"]["direction"],None)
        self.assertIsNone(rows[6]["range_id"])
        self.assertIsNone(rows[6]["child"])
        self.assertIn("parent_range_closed",rows[6]["diagnostics"])

    def test_wick_excursion_does_not_modify_parent(self):
        bs=bars([(130,90,110),(160,100,150),(145,110,120),
                 (135,115,125),(165,113,130),(145,110,140)])
        ready=state(level(bs[0],"low",bs[1].available_at_ms),
                    level(bs[1],"high",bs[2].available_at_ms))
        m=RangeOwnedStudy("4h")
        m.parent=StubParent([((),(),state(None,None)),((),(),state(None,None))]+[((),(),ready)]*4)
        rows=[m.update(b)[3] for b in bs]
        self.assertEqual(rows[3]["range_id"],rows[4]["range_id"])
        self.assertEqual(rows[4]["parent"],ready)
        self.assertIsNone(rows[4]["child"])
        self.assertIn("child_containment_reset",rows[4]["diagnostics"])
        self.assertEqual(rows[5]["child_epoch"],rows[3]["child_epoch"]+1)

    def test_child_initial_reset_is_not_choch(self):
        bs=bars([(120,100,110),(115,105,110),(125,106,123),(130,95,97)])
        m=ChildStructure("4h","previous_wick")
        m.update(bs[0],())
        m.update(bs[1],(swing(bs,0,"high",1,1),))
        self.assertEqual(m.update(bs[2],())[0].kind,"initial_break")
        self.assertEqual(m.phase,"initial")
        self.assertEqual(m.update(bs[3],())[0].kind,"Initial Reset")
        self.assertEqual(m.phase,"initial")

    def test_child_bos_and_reversal_do_not_move_parent_boundaries(self):
        bs=bars([(120,80,100),(200,100,180),(150,100,120),
                 (120,100,110),(115,105,110),(130,110,125),
                 (150,125,145),(145,120,130),(135,105,108),
                 (160,125,155),(145,95,98),(175,110,170),(210,125,205)])
        ready=state(level(bs[0],"low",bs[1].available_at_ms),
                    level(bs[1],"high",bs[2].available_at_ms))
        obs={4:(3,"high"),6:(5,"low"),7:(6,"high")}
        for method in ("previous_wick","minute_pw"):
            m=RangeOwnedStudy("4h",method)
            source=[]
            for i,b in enumerate(bs):
                raw=()
                if i in obs:
                    j,side=obs[i]
                    raw=(replace(swing(bs,j,side,i,1),method=method),)
                parent=state(None,None) if i<2 else ready if i<12 else state(ready["strong"],None)
                source.append((raw,(),parent))
            m.parent=StubParent(source)
            rows=[m.update(b) for b in bs]
            self.assertEqual(rows[5][2][0].kind,"initial_break")
            self.assertEqual(rows[8][3]["child"]["weak"]["price_units"],150)
            e=rows[9][2][0]
            self.assertEqual((e.kind,e.level.price_units,e.protection.price_units),("BOS",150,105))
            self.assertEqual(rows[10][2][0].kind,"CHoCH")
            self.assertEqual(rows[11][2][0].kind,"Failed CHoCH")
            for i in range(2,12):
                self.assertEqual(rows[i][3]["parent"],ready)
                self.assertEqual(rows[i][3]["range_id"],rows[2][3]["range_id"])
            self.assertIsNone(rows[12][3]["child"])

    def test_parent_exact_parity_and_prefix(self):
        bs=fixture_module.AdaptiveTests().fixture(1800,"15m")
        def run(data):
            m=RangeOwnedStudy("15m")
            baseline=ExternalStudy("15m")
            ix=RangeSeries("15m")
            rows=[]
            for b in data:
                raw,outer,inner,s=m.update(b)
                self.assertEqual((raw,outer,s["parent"]),baseline.update(b))
                ix.append_owned(b,raw,outer,inner,s)
                rows.append((raw,outer,inner,s))
                if inner:
                    self.assertTrue(s["range_id"])
                    self.assertFalse(outer)
                    self.assertLess(s["range_available_at_ms"],b.available_at_ms)
                    for e in inner:
                        self.assertLess(e.level.qualified_at_ms,e.confirmed_at_ms)
                        self.assertGreaterEqual(e.level.origin_ms,s["child_started_ms"])
                        self.assertTrue(s["range_bounds"][0]<=e.level.price_units<=s["range_bounds"][1])
            return rows,ix
        full,index=run(bs)
        self.assertGreater(index.counts["parent_range_opened"],0)
        self.assertGreater(index.counts["child_segment_started"],0)
        for n in (300,900):
            pre,other=run(bs[:n])
            t=bs[n-1].available_at_ms
            self.assertEqual(pre,full[:n])
            self.assertEqual(index.project(0,t,t),other.project(0,t,t))
            self.assertEqual(index.state_at(t),other.state_at(t))

    def test_cross_timeframe_context_is_asof_not_a_reset(self):
        series={}
        for tf in WIDTHS:
            bs=fixture_module.AdaptiveTests().fixture(600,tf)
            m=RangeOwnedStudy(tf)
            ix=RangeSeries(tf)
            for b in bs:
                raw,outer,inner,s=m.update(b)
                ix.append_owned(b,raw,outer,inner,s)
            series[tf]=ix
        end=600*WIDTHS["4h"]
        view=SimpleNamespace(store=SimpleNamespace(cutoff=end,canonical_key="c",derived_key="d"),quality_fingerprint="q")
        r=RangeIndex(view,"range-pw",series).project(0,end,end)
        self.assertEqual(r["range_version"],1)
        self.assertFalse(r["research_accepted"])
        for e in r["events"]:
            if e["timeframe"]=="15m":
                self.assertEqual(e["context4h_range_id"],series["4h"].owner_at(e["confirmed_at_ms"]))
