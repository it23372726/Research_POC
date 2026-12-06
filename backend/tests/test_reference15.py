from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.contracts import CompletedCandle,M15,H4
from research_poc.engine.reference15 import (
    START,Settings,Noise,ATR,Evidence,DirectionalChange,Internal,Geometry,Pivot,Wick,Reference15,
)
from copy import deepcopy


def bar(i,c,h=None,l=None,complete=True):
    t=START+i*M15
    return CompletedCandle("15m",t,t+M15,c,h if h is not None else c+10,
                           l if l is not None else c-10,c,t,t,1,complete)


def pivot(side,price,i,qualified,provenance="raw",counter=None):
    return Pivot(side,price,Wick(price,START+i*M15,START+i*M15),START+qualified*M15,
                 None if counter is None else counter.units,counter,provenance)


def apply(state,b,p=None,buffer=.01):
    pre=deepcopy(state)
    state.on_pivot(p)
    event=state.detect(pre,b,buffer)
    state.geometry(b)
    return event


class ReferenceTests(unittest.TestCase):
    def test_noise_warmup_and_shock_clip(self):
        s=Settings(10,noise_length=8)
        n=Noise()
        for c in range(9):
            n.update(float(c),s)
        self.assertTrue(n.ready(s))
        self.assertAlmostEqual(n.value,1)
        n.update(1000.,s)
        self.assertAlmostEqual(n.value,1+4/9)

    def test_atr_wilder_seed_and_update(self):
        a=ATR()
        for i in range(5):
            a.update(101,99,100,5)
        self.assertEqual(a.value,2)
        a.update(110,100,105,5)
        self.assertAlmostEqual(a.value,3.6)

    def test_evidence_is_sticky_until_opposite_threshold(self):
        s=Settings(1)
        e=Evidence()
        e.update(100,1,s)
        self.assertEqual(e.direction,1)
        e.update(-1,1,s)
        self.assertEqual(e.direction,1)
        e.update(-100,1,s)
        self.assertEqual(e.direction,-1)

    def test_dc_close_qualifies_and_threshold_freezes(self):
        dc=DirectionalChange()
        self.assertIsNone(dc.update(bar(0,1000),1))
        low=dc.update(bar(1,1100),1)
        self.assertEqual(low.side,-1)
        self.assertIsNone(dc.update(bar(2,1200),2))
        self.assertIsNone(dc.update(bar(3,1050),.1))
        high=dc.update(bar(4,1000),.1)
        self.assertEqual(high.side,1)
        self.assertEqual(high.wick.bar_ms,START+2*M15)

    def test_dc_ambiguous_qualification_wick_excludes_counter_wick(self):
        dc=DirectionalChange()
        dc.update(bar(0,1000),1)
        dc.update(bar(1,1100),1)
        p=dc.update(bar(2,1000,1300,900),1)
        self.assertEqual(p.side,1)
        self.assertEqual(p.wick.units,1300)
        self.assertEqual(p.counter_close,1000)
        self.assertIsNone(p.counter_wick)

    def test_dc_recovers_counter_wick_after_final_extreme(self):
        dc=DirectionalChange()
        dc.update(bar(0,1000),1)
        dc.update(bar(1,1100),1)
        dc.update(bar(2,1200,1300,900),1)
        dc.update(bar(3,1150,1250,1050),1)
        p=dc.update(bar(4,1100,1200,1030),1)
        self.assertEqual(p.wick.units,1300)
        self.assertEqual(p.counter_wick.units,1030)

    def test_bootstrap_is_not_bos_or_protection(self):
        st=Internal()
        st.on_pivot(pivot(1,1200,0,1))
        st.on_pivot(pivot(-1,900,1,2))
        e=apply(st,bar(3,1300))
        self.assertEqual(e.kind,"Bootstrap Resolve")
        self.assertEqual(st.direction,1)
        self.assertFalse(st.confirmed)
        self.assertEqual(st.protected,{})
        self.assertEqual(apply(st,bar(4,800)).kind,"Priming Reset")
        self.assertEqual(st.direction,0)

    def test_weak_cannot_confirm_bos_on_qualification_bar(self):
        st=Internal(direction=1)
        p=pivot(1,1200,0,2,counter=Wick(1000,START+M15,START+M15))
        self.assertIsNone(apply(st,bar(2,1300),p))
        e=apply(st,bar(3,1400,1500,800))
        self.assertEqual(e.kind,"BOS")
        self.assertEqual(e.promoted.wick.units,1000)
        self.assertEqual(e.promoted.provenance,"bos_strong")
        self.assertTrue(st.confirmed)

    def test_choch_is_provisional_failed_reclaim_resets(self):
        st=Internal(direction=1,confirmed=True)
        st.protected[-1]=pivot(-1,1000,0,1,"bos_strong")
        st.weak[1]=pivot(1,1400,0,1,"weak")
        e=apply(st,bar(2,900))
        self.assertEqual(e.kind,"CHoCH")
        self.assertEqual((st.direction,st.phase),(1,-1))
        self.assertFalse(st.protected)
        e=apply(st,bar(3,1500))
        self.assertEqual(e.kind,"Failed CHoCH")
        self.assertEqual((st.direction,st.phase),(0,0))

    def test_transition_bos_confirms_new_direction(self):
        st=Internal(direction=1,phase=-1,confirmed=True,
                    reclaim=pivot(1,1500,0,1))
        st.weak[-1]=pivot(-1,900,1,2,"weak")
        st.pullback[1]=Geometry(1100,Wick(1200,START+2*M15,START+2*M15))
        e=apply(st,bar(3,800))
        self.assertEqual(e.kind,"BOS")
        self.assertEqual((st.direction,st.phase),(-1,0))
        self.assertEqual(st.protected[1].wick.units,1200)

    def test_fixed_anchor_prior_scale_prefix_and_gap(self):
        s=Settings(10)
        bars=[bar(i,10000+(i%9)*200) for i in range(260)]
        a,b=Reference15(s),Reference15(s)
        full=[a.step(c) for c in bars]
        self.assertEqual([b.step(c) for c in bars[:100]],full[:100])
        self.assertFalse(full[16]["ready"])
        self.assertTrue(full[17]["ready"])
        self.assertIsNone(full[255]["vol4_before"])
        self.assertIsNotNone(full[256]["vol4_before"])
        with self.assertRaises(ValueError):
            b.step(bars[101])

    def test_invalid_settings_and_incomplete_candle(self):
        with self.assertRaises(ValueError):
            Settings(0)
        with self.assertRaises(ValueError):
            Reference15(Settings(10)).step(bar(0,1000,complete=False))
