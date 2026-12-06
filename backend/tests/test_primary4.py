from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.contracts import CompletedCandle,M15,H4
from research_poc.engine.reference15 import Settings,Evidence,START
from research_poc.engine.primary4 import Primary4,PrimarySettings,Point,Level,Geometry,CombinedCandidate

def bar(i,c,h=None,l=None):
    t=START+i*M15
    return CompletedCandle("15m",t,t+M15,c,h if h is not None else c+10,
        l if l is not None else c-10,c,t,t,1,True)

def evt(kind,d,anchor=None,promoted=None):
    return SimpleNamespace(kind=kind,direction=d,transition_anchor_ms=anchor,promoted=promoted)

def seeded(hybrid=False):
    p=Primary4(Settings(10),PrimarySettings(hybrid=hybrid))
    ev=Evidence()
    p.start_impulse(1,Geometry(Point(12000,START,START),11900),START,ev)
    p.priming=Level(Point(8000,START,START),START+M15,"15m_bos_seed")
    return p,ev

def block(c=13000):
    return [bar(i,c, c+100,c-100) for i in range(16)]

class PrimaryTests(unittest.TestCase):
    def test_only_real_bos_seeds_priming(self):
        p=Primary4(Settings(10))
        ev=Evidence()
        p.on15(bar(0,10000),evt("Bootstrap Resolve",1),ev,2.,10.)
        self.assertEqual(p.leg,0)
        w=SimpleNamespace(units=9000,bar_ms=START,minute_ms=START)
        strong=SimpleNamespace(wick=w,provenance="bos_strong")
        p.on15(bar(1,10000),evt("BOS",1,promoted=strong),ev,2.,10.)
        self.assertEqual(p.leg,1)
        self.assertFalse(p.ready)
        self.assertEqual(p.priming.provenance,"15m_bos_seed")

    def test_choch_only_qualifies_weak(self):
        p,ev=seeded()
        p.on15(bar(1,11000),evt("CHoCH",-1),ev,2.,10.)
        self.assertEqual(p.cycle,"pullback")
        self.assertEqual(p.weak.point.price_units,12000)
        self.assertEqual(p.weak.qualified_at_ms,START+2*M15)

    def test_hybrid_requires_real_choch_anchor(self):
        p,ev=seeded(True)
        ev.bear=8
        p.on15(bar(1,11000),None,ev,2.,10.)
        self.assertEqual(p.cycle,"candidate")
        p.on15(bar(2,10000),evt("BOS",-1),ev,2.,10.)
        p.on15(bar(3,9900),None,ev,2.,10.)
        self.assertIsNone(p.weak)
        p.on15(bar(4,9800),evt("CHoCH",-1),ev,2.,10.)
        self.assertEqual(p.cycle,"pullback")

    def test_final_slot_cannot_create_and_break_weak(self):
        p,ev=seeded()
        snap=p.snapshot_target()
        bars=block()
        p.on15(bars[-1],evt("CHoCH",-1),ev,2.,10.)
        self.assertIsNone(p.close4(bars,snap,10.,ev))

    def test_first_bos_without_recovery_choch_and_final_wick(self):
        p,ev=seeded()
        p.on15(bar(1,11000),evt("CHoCH",-1),ev,2.,10.)
        snap=p.snapshot_target()
        bars=block()
        bars[-1]=bar(15,13000,13100,9000)
        p.on15(bars[-1],None,ev,2.,10.)
        e=p.close4(bars,snap,10.,ev)
        self.assertEqual(e["kind"],"BOS")
        self.assertEqual(e["promoted"]["point"]["price_units"],9000)
        self.assertEqual(e["promoted"]["provenance"],"bos_strong")
        self.assertEqual(e["at_ms"],START+H4)
        self.assertEqual(p.impulse.point.geometry,"close_seed")
        self.assertIsNone(p.impulse.point.source_minute_ms)

    def test_failed_anchor_revokes_current_pullback(self):
        p,ev=seeded()
        p.on15(bar(1,11000),evt("CHoCH",-1),ev,2.,10.)
        snap=p.snapshot_target()
        p.on15(bar(2,13000),evt("Failed CHoCH",-1,START+M15),ev,2.,10.)
        self.assertIsNone(p.weak)
        self.assertIsNone(p.close4(block(),snap,10.,ev))

    def test_recovery_failure_returns_to_same_weak(self):
        p,ev=seeded()
        p.on15(bar(1,11000),evt("CHoCH",-1),ev,2.,10.)
        w=p.weak
        p.on15(bar(2,11500),evt("CHoCH",1),ev,2.,10.)
        self.assertEqual(p.cycle,"recovery")
        p.on15(bar(3,10900),evt("Failed CHoCH",1),ev,2.,10.)
        self.assertEqual(p.cycle,"pullback")
        self.assertEqual(p.weak,w)

    def test_protected_break_priority_and_failed_reclaim_provenance(self):
        p,ev=seeded()
        p.ready=True
        p.direction=1
        p.protected=Level(Point(10000,START,START),START+M15,"bos_strong")
        e=p.close4(block(9000),p.snapshot_target(),10.,ev)
        self.assertEqual(e["kind"],"CHoCH")
        self.assertEqual(p.phase,-1)
        self.assertEqual(p.direction,1)
        bars=[bar(i,13000) for i in range(16,32)]
        e=p.close4(bars,p.snapshot_target(),10.,ev)
        self.assertEqual(e["kind"],"Failed CHoCH")
        self.assertEqual(p.protected.provenance,"failed_choch_reclaim")
        self.assertEqual(p.phase,0)

    def test_no_prior_volatility_no_confirmation_and_duplicate_rejected(self):
        p,ev=seeded()
        self.assertIsNone(p.close4(block(),p.snapshot_target(),None,ev))
        b=block()
        b[-1]=b[-2]
        with self.assertRaises(ValueError):
            p.close4(b,p.snapshot_target(),10.,ev)

    def test_prefix_invariance_both_modes(self):
        bars=[bar(i,100000+(i%17)*500) for i in range(480)]
        for hybrid in (False,True):
            a=CombinedCandidate(Settings(10),PrimarySettings(hybrid=hybrid))
            b=CombinedCandidate(Settings(10),PrimarySettings(hybrid=hybrid))
            full=[a.step(x) for x in bars]
            prefix=[b.step(x) for x in bars[:250]]
            self.assertEqual(prefix,full[:250])
            self.assertTrue(all(r["at_ms"]%H4==0 for r in full if r["primary_event"]))
