import unittest
from dataclasses import replace
from types import SimpleNamespace

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import AdaptiveStudy, PROFILES
from research_poc.smc.adaptive_structure import AdaptiveStructure
from research_poc.smc.adaptive_structure_workspace import StructureSeries, StructureIndex
from test_smc_nested_cycles import bars, swing
import test_smc_adaptive_legs as fixture_module


class AdaptiveStructureTests(unittest.TestCase):
    def run_fixture(self, values, observations):
        bs=bars(values)
        d=AdaptiveStructure("4h","medium")
        rows=[]
        for i,b in enumerate(bs):
            ss=tuple(swing(bs,j,side,i,1) for j,side in observations.get(i,()))
            es=d.update(b,ss)
            rows.append((es,d.snapshot()))
        return rows

    def test_continuation_reversal_and_protection(self):
        vals=[(120,100,110),(115,105,110),(114,103,108),(125,106,123),
              (140,122,135),(132,119,124),(130,115,118),(137,121,133),
              (145,125,142),(141,124,130),(139,110,112)]
        rows=self.run_fixture(vals,{1:[(0,"high")],2:[(1,"low")],5:[(4,"high")],7:[(6,"low")]})
        a=rows[3][0][0]
        self.assertEqual((a.event.kind,a.event.protection.price_units),("initial_break",100))
        b=rows[8][0][0]
        self.assertEqual((b.event.kind,b.event.level.price_units,b.event.protection.price_units),("BOS",140,115))
        c=rows[10][0][0]
        self.assertEqual((c.event.kind,c.basis,c.event.level.price_units),("CHoCH","protected_level",115))

    def test_inside_range_reference_break_does_not_claim_outer_break(self):
        vals=[(120,100,110),(115,105,110),(125,106,123),(160,125,150),
              (148,126,140),(140,120,130),(145,125,138),(142,125,135),
              (150,128,148),(155,121,130),(152,115,118),(151,98,99)]
        rows=self.run_fixture(vals,{1:[(0,"high")],2:[(1,"low")],4:[(3,"high")],6:[(5,"low")],7:[(6,"high")]})
        self.assertEqual(rows[7][1]["context"]["high"]["price_units"],160)
        self.assertEqual(rows[7][1]["references"]["high"]["price_units"],145)
        e=rows[8][0][0]
        self.assertEqual((e.event.kind,e.event.level.price_units,e.basis),("BOS",145,"selected_reference"))
        self.assertEqual(rows[8][1]["context"]["high"]["price_units"],160)
        self.assertEqual(e.event.protection.price_units,125)
        self.assertEqual(rows[9][0],())
        self.assertEqual(rows[10][0][0].basis,"protected_level")
        self.assertEqual(rows[10][0][0].event.kind,"CHoCH")

    def test_reference_reversal_retains_unbroken_protection(self):
        vals=[(120,100,110),(115,105,110),(125,106,123),
              (140,125,135),(135,120,125),(139,126,135),
              (130,110,115),(145,120,142)]
        rows=self.run_fixture(vals,{1:[(0,"high")],2:[(1,"low")],
                                    4:[(3,"high")],5:[(4,"low")]})
        self.assertEqual(rows[5][1]["strong"]["price_units"],100)
        e=rows[6][0][0]
        self.assertEqual((e.event.kind,e.basis,e.event.level.price_units),
                         ("CHoCH","selected_reference",120))
        self.assertEqual(rows[6][1]["context"]["low"]["price_units"],100)
        self.assertEqual(rows[6][1]["phase"],"transition")
        e=rows[7][0][0]
        self.assertEqual((e.event.kind,e.basis),("Failed CHoCH","protected_level"))
        self.assertEqual(rows[7][1]["direction"],"bullish")

    def test_late_crossed_reference_is_not_replayed(self):
        vals=[(120,100,110),(125,105,123),(119,103,110),(130,105,128)]
        rows=self.run_fixture(vals,{2:[(0,"high")]})
        self.assertIn("selected_already_close_broken",rows[2][1]["diagnostics"])
        self.assertEqual(rows[2][1]["references"],{})
        self.assertFalse(rows[3][0])

    def test_touch_and_wick_not_break_and_no_same_close(self):
        vals=[(120,100,110),(115,105,110),(125,101,120),(126,105,119),(128,106,125)]
        rows=self.run_fixture(vals,{1:[(0,"high")]})
        self.assertFalse(rows[1][0]); self.assertFalse(rows[2][0]); self.assertFalse(rows[3][0])
        self.assertEqual(rows[4][0][0].event.kind,"initial_break")

    def test_gap_and_future_evidence(self):
        bs=bars([(120,100,110),(115,105,110),(125,106,123),(127,110,124)])
        d=AdaptiveStructure("4h","medium")
        d.update(bs[0],())
        with self.assertRaises(ValueError):
            d.update(bs[1],(swing(bs,0,"high",2,1),))
        d=AdaptiveStructure("4h","medium")
        d.update(bs[0],())
        d.update(bs[2],())
        self.assertIn("discontinuity",d.snapshot()["diagnostics"])
        self.assertEqual(d.snapshot()["references"],{})

    def test_real_pw_unchanged_path_and_prefix(self):
        fixture=fixture_module.AdaptiveTests().fixture()
        def run(bs,p):
            path=AdaptiveStudy("15m",p)
            machine=AdaptiveStructure("15m",p)
            idx=StructureSeries("15m",p)
            trace=[]
            for b in bs:
                raw,ss,state=path.update(b)
                events=machine.update(b,ss)
                snap=machine.snapshot()
                idx.append_structure(b,raw,ss,state,snap,events)
                trace.append((raw,ss,state,events,snap))
            idx.finish()
            return trace,idx
        for p in PROFILES:
            full,index=run(fixture,p)
            old=AdaptiveStudy("15m",p)
            for b,row in zip(fixture,full):
                self.assertEqual(old.update(b),row[:3])
            self.assertGreater(len(index.events),0)
            for n in (300,950):
                pre,other=run(fixture[:n],p)
                t=fixture[n-1].available_at_ms
                self.assertEqual(pre,full[:n])
                self.assertEqual(index.project(0,t,t),other.project(0,t,t))
                self.assertEqual(index.state_at(t),other.state_at(t))

    def test_projection_identity(self):
        series={}
        for tf in WIDTHS:
            bs=fixture_module.AdaptiveTests().fixture(600,tf)
            path=AdaptiveStudy(tf,"fine")
            machine=AdaptiveStructure(tf,"fine")
            idx=StructureSeries(tf,"fine")
            for b in bs:
                raw,ss,state=path.update(b)
                events=machine.update(b,ss)
                idx.append_structure(b,raw,ss,state,machine.snapshot(),events)
            idx.finish()
            series[tf]=idx
        end=600*WIDTHS["4h"]
        v=SimpleNamespace(store=SimpleNamespace(cutoff=end,canonical_key="c",derived_key="d"),quality_fingerprint="q")
        r=StructureIndex(v,"adaptive-smc-fine",series).project(0,end,end)
        self.assertFalse(r["selection_only"])
        self.assertEqual(r["adaptive_structure_version"],1)
        self.assertTrue(r["events"])
        self.assertFalse(r["research_accepted"])
