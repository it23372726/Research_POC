import unittest
from dataclasses import replace

from research_poc.smc.adaptive_legs import AdaptiveStudy, PROFILES
from research_poc.smc.adaptive_lifecycle import AdaptiveLifecycle
from research_poc.smc.adaptive_lifecycle_workspace import LifecycleSeries
from test_smc_nested_cycles import bars, swing
import test_smc_adaptive_legs as fixture_module


# Establish bullish structure, break its Strong, then break a smaller
# countertrend reference inside the bearish transition, then invalidate.
VALUES=[(120,100,110),(115,105,110),(125,106,123),
        (140,122,135),(135,120,125),(145,125,142),
        (138,110,112),(130,100,105),(128,103,117),
        (132,108,125),(136,115,134),(150,122,148)]
OBS={1:[(0,"high")],2:[(1,"low")],4:[(3,"high")],
     5:[(4,"low")],8:[(7,"low")],9:[(8,"high")]}
# Low at 4 must be followed by a selected high before the low at 7.
OBS[7]=[(5,"high")]


class LifecycleTests(unittest.TestCase):
    def run_fixture(self, values, observations, mirror=False):
        bs=bars(values)
        if mirror:
            bs=[replace(b,open_units=400-b.open_units,close_units=400-b.close_units,
                        high_units=400-b.low_units,low_units=400-b.high_units,
                        high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
        m=AdaptiveLifecycle("4h","fine")
        rows=[]
        for i,b in enumerate(bs):
            ss=tuple(swing(bs,j,("low" if side=="high" else "high") if mirror else side,i,1)
                     for j,side in observations.get(i,()))
            events=m.update(b,ss)
            rows.append((events,m.snapshot()))
        return rows

    def test_transition_minor_reference_break_does_not_flip_or_promote(self):
        rows=self.run_fixture(VALUES,OBS)
        self.assertEqual(rows[2][0][0].event.kind,"initial_break")
        self.assertIsNone(rows[2][1]["confirmed_direction"])
        self.assertEqual(rows[5][0][0].event.kind,"BOS")
        self.assertEqual(rows[5][1]["confirmed_direction"],"bullish")
        self.assertEqual(rows[6][0][0].event.kind,"CHoCH")
        self.assertEqual(rows[6][1]["strong"]["price_units"],145)
        self.assertEqual(rows[6][1]["confirmed_direction"],"bullish")
        e=rows[9][0]
        self.assertFalse(e)
        e=rows[10][0][0]
        self.assertEqual(e.event.kind,"Reference Break")
        self.assertIsNone(e.event.protection)
        self.assertEqual(rows[10][1]["phase"],"transition")
        self.assertEqual(rows[10][1]["direction"],"bearish")
        self.assertEqual(rows[10][1]["active_direction"],"bullish")
        self.assertEqual(rows[10][1]["strong"],rows[6][1]["strong"])
        self.assertEqual(rows[11][0][0].event.kind,"Failed CHoCH")
        self.assertEqual(rows[11][1]["confirmed_direction"],"bullish")

    def test_transition_confirmation_requires_own_target(self):
        vals=VALUES[:10]+[(125,95,98)]
        rows=self.run_fixture(vals,OBS)
        e=rows[10][0][0]
        self.assertEqual(e.event.kind,"BOS")
        self.assertEqual(e.event.level.price_units,100)
        self.assertEqual(rows[10][1]["confirmed_direction"],"bearish")

    def test_initial_reset_is_not_choch(self):
        vals=[(120,100,110),(115,105,110),(125,106,123),(130,95,97)]
        rows=self.run_fixture(vals,{1:[(0,"high")]})
        self.assertEqual(rows[2][0][0].event.kind,"initial_break")
        self.assertEqual(rows[3][0][0].event.kind,"Initial Reset")
        self.assertEqual(rows[3][1]["phase"],"initial")
        self.assertIsNone(rows[3][1]["confirmed_direction"])

    def test_mirror(self):
        a=self.run_fixture(VALUES,OBS)
        b=self.run_fixture(VALUES,OBS,True)
        for (ae,_),(be,_) in zip(a,b):
            self.assertEqual([x.event.kind for x in ae],[x.event.kind for x in be])
            for x,y in zip(ae,be):
                self.assertEqual(x.event.level.price_units,400-y.event.level.price_units)
                if x.event.protection:
                    self.assertEqual(x.event.protection.price_units,400-y.event.protection.price_units)

    def test_provisional_target_cannot_be_replaced_by_smaller_one(self):
        vals=[(120,100,110),(115,105,110),(125,106,123),
              (160,125,150),(148,126,140),(140,120,130),
              (145,125,138),(142,125,135),(150,128,148),
              (165,129,162)]
        rows=self.run_fixture(vals,{1:[(0,"high")],2:[(1,"low")],
              4:[(3,"high")],6:[(5,"low")],7:[(6,"high")]})
        self.assertEqual(rows[7][1]["continuation_target"]["price_units"],160)
        self.assertEqual(rows[8][0][0].event.kind,"Reference Break")
        self.assertEqual(rows[8][1]["phase"],"initial")
        self.assertEqual(rows[9][0][0].event.kind,"BOS")
        self.assertEqual(rows[9][0][0].event.level.price_units,160)

    def test_same_close_touch_and_gap(self):
        vals=[(120,100,110),(115,105,110),(125,101,120),
              (126,105,119),(128,106,125)]
        rows=self.run_fixture(vals,{1:[(0,"high")]})
        self.assertTrue(all(not e for e,_ in rows[:4]))
        self.assertEqual(rows[4][0][0].event.kind,"initial_break")
        bs=bars(vals)
        m=AdaptiveLifecycle("4h","fine")
        m.update(bs[0],())
        m.update(bs[1],(swing(bs,0,"high",1,1),))
        m.update(bs[4],())
        self.assertEqual(m.snapshot()["phase"],"unresolved")
        self.assertIn("discontinuity",m.snapshot()["diagnostics"])

    def test_real_detector_prefix_and_state_invariants(self):
        bs=fixture_module.AdaptiveTests().fixture()
        def run(data,p):
            path=AdaptiveStudy("15m",p)
            m=AdaptiveLifecycle("15m",p)
            idx=LifecycleSeries("15m",p)
            trace=[]
            for b in data:
                raw,ss,st=path.update(b)
                es=m.update(b,ss)
                snap=m.snapshot()
                idx.append_lifecycle(b,raw,ss,st,snap,es)
                trace.append((raw,ss,st,es,snap))
            idx.finish()
            return trace,idx
        for p in PROFILES:
            full,index=run(bs,p)
            self.assertTrue(index.events)
            old=AdaptiveStudy("15m",p)
            for i,(raw,ss,st,events,snap) in enumerate(full):
                self.assertEqual(old.update(bs[i]),(raw,ss,st))
                for item in events:
                    e=item.event
                    self.assertLess(e.level.qualified_at_ms,e.confirmed_at_ms)
                    if e.kind=="CHoCH":
                        self.assertEqual((item.before,item.after,item.basis),("confirmed","transition","protected_level"))
                    if e.kind=="Reference Break":
                        self.assertEqual(item.before,item.after)
                        self.assertEqual(item.confirmed_before,item.confirmed_after)
                        self.assertEqual(item.phase_direction_before,item.phase_direction_after)
                        self.assertIsNone(e.protection)
                        self.assertEqual(snap["strong"],full[i-1][4]["strong"])
                    if e.kind=="BOS":
                        self.assertEqual(item.after,"confirmed")
            for n in (300,950):
                pre,other=run(bs[:n],p)
                t=bs[n-1].available_at_ms
                self.assertEqual(pre,full[:n])
                self.assertEqual(index.project(0,t,t),other.project(0,t,t))
                self.assertEqual(index.state_at(t),other.state_at(t))
