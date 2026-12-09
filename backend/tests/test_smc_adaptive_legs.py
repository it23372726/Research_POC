import random
import unittest
from dataclasses import replace
from math import log
from types import SimpleNamespace

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import AdaptiveLegs, AdaptiveStudy, PROFILES, positive_leg
from research_poc.smc.adaptive_workspace import AdaptiveSeries, AdaptiveIndex
from test_smc_nested_cycles import bars


class AdaptiveTests(unittest.TestCase):
    def fixture(self, n=1800, tf="15m"):
        r=random.Random(61)
        c=100000
        values=[]
        for i in range(n):
            scale=1500 if i<350 else 180 if i<1100 else 650
            c+=r.randrange(-scale,scale+1)
            values.append((c+r.randrange(1,scale),c-r.randrange(1,scale),c))
        return bars(values,tf)

    def run_study(self, bs, p="medium"):
        d=AdaptiveStudy(bs[0].timeframe,p)
        out=AdaptiveSeries(bs[0].timeframe,p)
        results=[]
        for b in bs:
            raw, selected, state=d.update(b)
            out.append_adaptive(b,raw,selected,state)
            results.append((raw,selected,state))
        out.finish()
        return results,out

    def test_prefix_and_projection(self):
        bs=self.fixture()
        full,index=self.run_study(bs)
        for n in (100,500,1210):
            prefix,other=self.run_study(bs[:n])
            self.assertEqual(prefix,full[:n])
            t=bs[n-1].available_at_ms
            self.assertEqual(index.project(0,t,t),other.project(0,t,t))
            self.assertEqual(index.state_at(t),other.state_at(t))

    def test_path_geometry_and_evidence(self):
        bs=self.fixture()
        for p in PROFILES:
            rows,index=self.run_study(bs,p)
            selected=[s for _,ss,_ in rows for s in ss]
            self.assertGreater(len(selected),5)
            self.assertTrue(all(positive_leg(a,b) for a,b in zip(selected,selected[1:])))
            raw={(s.side,s.source_minute_ms):s for rs,_,_ in rows for s in rs}
            for s in selected:
                self.assertEqual(s.price_units,raw[s.side,s.source_minute_ms].price_units)
                self.assertEqual(s.evidence_at_ms,raw[s.side,s.source_minute_ms].available_at_ms)
                self.assertLess(s.source_minute_ms,s.reversal_source_ms)
                self.assertLessEqual(s.evidence_at_ms,s.available_at_ms)
                self.assertAlmostEqual(s.threshold,s.scale*PROFILES[p])
                self.assertAlmostEqual(s.reversal_magnitude,abs(log(s.reversal_price_units/s.price_units)))
                self.assertGreaterEqual(s.reversal_magnitude,s.threshold)
            self.assertEqual(index.summary()["selected"],len(selected))

    def test_scale_adapts_after_volatility_contraction(self):
        rows,_=self.run_study(self.fixture())
        early=[s["scale"] for _,_,s in rows[250:350] if s["scale"]]
        quiet=[s["scale"] for _,_,s in rows[850:1050] if s["scale"]]
        self.assertTrue(early and quiet)
        self.assertLess(max(quiet),min(early))
        self.assertTrue(any(ss for _,ss,_ in rows[850:1050]))

    def test_scale_uses_prior_legs(self):
        from collections import deque
        from statistics import median
        from research_poc.smc.adaptive_legs import magnitude,WARMUP,WINDOW
        d=AdaptiveStudy("15m")
        prior=deque(maxlen=WINDOW)
        prev=None
        for b in self.fixture(800):
            raw,selected,state=d.update(b)
            for s in raw:
                scale=median(prior) if len(prior)>=WARMUP else None
                self.assertEqual(state["scale"],scale)
                for e in selected:
                    self.assertEqual(e.scale,scale)
                if prev and positive_leg(prev,s):
                    prior.append(magnitude(prev.price_units,s.price_units))
                prev=s

    def test_gap_resets_scale_and_does_not_connect_segments(self):
        bs=self.fixture()
        rows,index=self.run_study(bs[:500]+bs[520:])
        raw,selected,state=rows[500]
        self.assertIsNone(state["scale"])
        self.assertIsNone(state["pending"])
        self.assertIn("discontinuity",state["diagnostics"])
        self.assertFalse(selected)
        self.assertGreater(index.summary()["discontinuity"],0)

    def test_reject_future_and_wrong_geometry(self):
        bs=self.fixture(100)
        d=AdaptiveStudy("15m")
        for i,b in enumerate(bs):
            raw=d.detector.update(b)
            if raw:
                with self.assertRaises(ValueError):
                    d.machine.update(b,(replace(raw[0],available_at_ms=b.available_at_ms+1),))
                break
            d.machine.update(b,raw)
        else:
            self.fail("missing fixture raw swing")

    def test_selection_only_identity(self):
        series={}
        for tf in WIDTHS:
            _,series[tf]=self.run_study(self.fixture(400,tf))
        end=400*WIDTHS["4h"]
        view=SimpleNamespace(store=SimpleNamespace(cutoff=end,canonical_key="c",derived_key="d"),quality_fingerprint="q")
        run=AdaptiveIndex(view,"adaptive-pw-medium",series)
        r=run.project(0,end,end)
        self.assertTrue(r["selection_only"])
        self.assertEqual(r["events"],[])
        self.assertEqual(r["snapshot"]["levels"],[])
        self.assertEqual(r["adaptive_multiplier"],2.5)
        self.assertFalse(r["research_accepted"])
