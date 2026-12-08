import random
import unittest
from dataclasses import replace

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.nested_cycles import Cycle, CycleStudy, NestedStructure
from research_poc.smc.cycle_workspace import CycleSeries
from research_poc.smc.swings import Swing


def bars(values, tf="4h"):
    w = WIDTHS[tf]
    return [CompletedCandle(tf, i*w, (i+1)*w, c, h, l, c,
                            i*w+60000, i*w+120000, 1, True)
            for i, (h,l,c) in enumerate(values)]


def swing(bs, i, side, at, rank=2):
    b = bs[i]
    return Swing(b.timeframe, "previous_wick", 1, rank, side, getattr(b, side+"_units"),
                 b.open_ms, getattr(b, side+"_source_ms"), bs[at].available_at_ms, "H" if side == "high" else "L")


VALUES = [(110,90,100),(120,105,110),(115,100,108),(130,105,125),
          (160,128,150),(150,130,140),(145,120,130),(140,122,135),
          (146,125,140),(149,128,148),(165,125,162),(175,155,170),
          (177,92,95)]


def run_cycle(bs, scope="external"):
    d = Cycle(bs[0].timeframe, "previous_wick", scope)
    rank = 2 if scope == "external" else 1
    batch = {2:(swing(bs,1,"high",2,rank),),5:(swing(bs,4,"high",5,rank),),
             8:(swing(bs,7,"high",8,rank),)}
    out = []
    for i,b in enumerate(bs):
        e = d.advance(b,bs[:i+1],batch.get(i,()),1)
        out.append((e,d.snapshot()))
    return out


class CycleTests(unittest.TestCase):
    def test_screenshot_lower_high_cannot_replace_external_weak(self):
        bs = bars(VALUES)
        rows = run_cycle(bs)
        self.assertEqual(rows[3][0].event.kind,"initial_break")
        self.assertEqual(rows[3][1]["strong"]["price_units"],100)
        self.assertIsNone(rows[4][1]["weak"])
        for i in range(5,10):
            self.assertEqual(rows[i][1]["weak"]["price_units"],160)
            self.assertEqual(rows[i][1]["strong"]["price_units"],100)
            self.assertIsNone(rows[i][0])
        e = rows[10][0].event
        self.assertEqual((e.kind,e.level.price_units,e.protection.price_units),("BOS",160,120))
        self.assertIsNone(rows[10][1]["weak"])
        self.assertEqual(rows[12][0].event.kind,"CHoCH")
        self.assertEqual(rows[12][1]["phase"],"transition")

    def test_wick_touch_and_sweep_do_not_consume(self):
        bs = bars(VALUES)
        bs[9] = replace(bs[9],high_units=166,close_units=160,open_units=160)
        rows = run_cycle(bs)
        self.assertIsNone(rows[9][0])
        self.assertEqual(rows[9][1]["weak"]["price_units"],160)

    def test_failed_transition_explicit(self):
        bs=bars(VALUES+[(190,100,185)])
        rows=run_cycle(bs)
        e=rows[13][0]
        self.assertEqual(e.event.kind,"Failed CHoCH")
        self.assertTrue(e.transition_reclaim)
        self.assertEqual(rows[13][1]["phase"],"confirmed")
        self.assertEqual(e.event.direction,"bullish")

    def test_unqualified_impulse_can_reverse(self):
        bs=bars(VALUES[:5]+[(155,85,90)])
        d=Cycle("4h","previous_wick","external")
        for i,b in enumerate(bs):
            event=d.advance(b,bs[:i+1],(swing(bs,1,"high",2),) if i==2 else (),1)
        self.assertEqual(event.event.kind,"CHoCH")
        self.assertEqual(event.event.protection.price_units,160)
        self.assertEqual(d.phase,"transition")

    def test_late_smaller_rank_never_replaces_developing_extreme(self):
        bs=bars(VALUES[:6]+[(170,130,165),(160,140,150)])
        d=Cycle("4h","previous_wick","external")
        for i,b in enumerate(bs):
            ss=(swing(bs,1,"high",2),) if i==2 else (swing(bs,4,"high",7),) if i==7 else ()
            d.advance(b,bs[:i+1],ss,1)
        self.assertIsNone(d.weak)
        self.assertEqual(d.impulse.price_units,170)

    def test_mirror_symmetry(self):
        bs=bars(VALUES)
        full=run_cycle(bs)
        mirrored=[replace(b,open_units=400-b.open_units,close_units=400-b.close_units,
                          high_units=400-b.low_units,low_units=400-b.high_units,
                          high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
        d=Cycle("4h","previous_wick","external")
        for i,b in enumerate(mirrored):
            ss=tuple(swing(mirrored,j,"low",i) for j,k in ((1,2),(4,5),(7,8)) if i==k)
            e=d.advance(b,mirrored[:i+1],ss,1)
            a=full[i][0]
            self.assertEqual(e is None,a is None)
            if e:
                self.assertEqual((e.event.kind,e.event.level.price_units,e.event.protection.price_units),
                                 (a.event.kind,400-a.event.level.price_units,400-a.event.protection.price_units))

    def test_internal_event_keeps_preclose_parent_owner(self):
        bs=bars(VALUES)
        d=NestedStructure("4h")
        for b in bs[:3]:
            d.update(b,())
        for c in (d.external,d.internal):
            q=swing(bs,1,"high",2)
            c.bootstrap["high"]=c.level(q,bs[2].available_at_ms)
        events=d.update(bs[3],())
        self.assertEqual([x.scope for x in events],["external","internal"])
        self.assertIsNone(events[1].parent_cycle_id)
        parent=d.external.cycle_id
        d.update(bs[4],())
        d.update(bs[5],())
        for c in (d.external,d.internal):
            c.weak=c.level(swing(bs,4,"high",5),bs[5].available_at_ms)
            c.pullback=c.extreme_after(c.weak,d.bars)
        for b in bs[6:10]:
            d.update(b,())
        events=d.update(bs[10],())
        self.assertEqual(len(events),2)
        self.assertEqual(events[1].parent_cycle_id,parent)
        self.assertEqual(events[0].closed_cycle_id,parent)
        self.assertNotEqual(d.external.cycle_id,parent)

    def test_inner_bos_does_not_consume_outer_weak(self):
        bs = bars(VALUES)
        d = NestedStructure("4h")
        for b in bs[:3]:
            d.update(b, ())
        for c in (d.external, d.internal):
            q = swing(bs, 1, "high", 2)
            c.bootstrap["high"] = c.level(q, bs[2].available_at_ms)
        d.update(bs[3], ())
        for b in bs[4:9]:
            d.update(b, ())
        for c, i in ((d.external, 4), (d.internal, 7)):
            c.weak = c.level(swing(bs, i, "high", 8), bs[8].available_at_ms)
            c.pullback = c.extreme_after(c.weak, d.bars)
        old = d.external.snapshot()
        events = d.update(bs[9], ())
        self.assertEqual([(e.scope, e.event.kind) for e in events], [("internal", "BOS")])
        self.assertEqual(events[0].parent_cycle_id, old["cycle_id"])
        self.assertEqual(d.external.snapshot()["strong"], old["strong"])
        self.assertEqual(d.external.snapshot()["weak"], old["weak"])

    def test_proven_child_reversal_qualifies_actual_parent_impulse(self):
        values = [(110,90,100),(120,105,110),(115,100,108),(130,105,125),
                  (140,120,135),(150,130,145),(145,128,140),(170,138,166),
                  (160,110,115)]
        bs = bars(values)
        for proven in (True, False):
            d = NestedStructure("4h")
            for b in bs[:3]:
                d.update(b, ())
            for c in (d.external, d.internal):
                q = swing(bs, 1, "high", 2)
                c.bootstrap["high"] = c.level(q, bs[2].available_at_ms)
            d.update(bs[3], ())
            d.update(bs[4], ())
            d.internal.weak = d.internal.level(swing(bs, 4, "high", 4), bs[4].available_at_ms)
            d.internal.pullback = d.internal.extreme_after(d.internal.weak, d.bars)
            es = d.update(bs[5], ())
            self.assertEqual([(e.scope, e.event.kind) for e in es], [("internal", "BOS")])
            if not proven:
                d.internal.last_kind = "initial_break"
            for b in bs[6:8]:
                d.update(b, ())
            es = d.update(bs[8], ())
            self.assertEqual([(e.scope, e.event.kind) for e in es], [("internal", "CHoCH")])
            state = d.external.snapshot()
            self.assertEqual(state["strong"]["price_units"], 100)
            self.assertEqual(state["impulse"]["price_units"], 170)
            if proven:
                self.assertEqual(state["weak"]["price_units"], 170)
                self.assertEqual(state["weak"]["qualified_at_ms"], bs[8].available_at_ms)
                self.assertEqual(state["weak_evidence"]["child_event_id"], es[0].event.event_id)
            else:
                self.assertIsNone(state["weak"])

    def test_real_detector_prefix_ownership_and_projection(self):
        rng=random.Random(93)
        vals=[];c=10000
        for _ in range(600):
            c=max(500,c+rng.randrange(-120,121))
            vals.append((c+rng.randrange(1,80),c-rng.randrange(1,80),c))
        bs=bars(vals,"15m")
        def run(n):
            d=CycleStudy("15m")
            out=CycleSeries("15m")
            results=[]
            for b in bs[:n]:
                raw,events,state=d.update(b)
                results.append((raw,events,state))
                out.append_cycles(b,raw,events,state)
            return results,out
        full,index=run(len(bs))
        for n in (80,210,501):
            prefix,other=run(n)
            self.assertEqual(prefix,full[:n])
            cutoff=bs[n-1].available_at_ms
            self.assertEqual(index.state_at(cutoff),other.state_at(cutoff))
            self.assertEqual(index.project(0,cutoff,cutoff),other.project(0,cutoff,cutoff))
        events=[e for _,es,_ in full for e in es]
        self.assertTrue(any(e.scope=="external" for e in events))
        self.assertTrue(any(e.scope=="internal" for e in events))
        for e in events:
            self.assertLess(e.event.level.qualified_at_ms,e.event.confirmed_at_ms)
            self.assertEqual(e.event.protection.established_by,e.next_cycle_id)
        for (_,_,prev),(_,events,now) in zip(full,full[1:]):
            for scope in ("external","internal"):
                if prev[scope]["cycle_id"]==now[scope]["cycle_id"] and prev[scope]["cycle_id"]:
                    self.assertEqual(prev[scope]["strong"],now[scope]["strong"])
                    if prev[scope]["weak"] is not None:
                        self.assertEqual(prev[scope]["weak"],now[scope]["weak"])

    def test_discontinuity_resets_both_and_future_input_rejected(self):
        bs=bars(VALUES)
        d=NestedStructure("4h")
        d.update(bs[0],())
        with self.assertRaises(ValueError):
            d.update(bs[1],(swing(bs,0,"high",2,1),))
        d=NestedStructure("4h")
        d.update(bs[0],())
        d.update(bs[2],())
        self.assertEqual(d.segment,2)
        self.assertIsNone(d.external.strong)
        self.assertIsNone(d.internal.strong)
