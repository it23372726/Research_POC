import random
import unittest
from dataclasses import replace
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.internal import InternalStructure, InternalStudy
from research_poc.smc.relative_pullback import RelativeSwing
from test_smc_minute_pw import outside


def bar(i, h, l, c, tf="15m", complete=True, trades=1):
    w = WIDTHS[tf]
    return CompletedCandle(tf, i*w, (i+1)*w, c, h, l, c, i*w+60000, i*w, trades, complete)


def swing(b, side, trigger, segment=1, method="previous_wick"):
    return RelativeSwing(b.timeframe, method, segment, 1, side, getattr(b, side+"_units"),
                         b.open_ms, getattr(b, side+"_source_ms"), trigger.available_at_ms,
                         "H" if side=="high" else "L", getattr(b,"low_units" if side=="high" else "high_units"),
                         trigger.open_ms,b.open_ms)


def sequence(tf="15m"):
    values=[(110,90,100),(120,95,110),(115,100,108),(125,104,124),
            (140,115,135),(135,120,125),(150,118,145),(145,100,110),
            (125,90,95),(118,98,105),(110,80,85)]
    bs=[bar(i,*v,tf=tf) for i,v in enumerate(values)]
    batches={2:(swing(bs[1],"high",bs[2]),),3:(swing(bs[2],"low",bs[3]),),
             5:(swing(bs[4],"high",bs[5]),),6:(swing(bs[5],"low",bs[6]),),
             8:(swing(bs[7],"high",bs[8]),),9:(swing(bs[8],"low",bs[9]),)}
    return bs,batches


class InternalTests(unittest.TestCase):
    def test_bootstrap_bos_choch_exact_protection(self):
        bs,batches=sequence()
        d=InternalStructure("15m")
        es=[]; states=[]
        for i,b in enumerate(bs[:8]):
            es.extend(d.update(b,batches.get(i,())))
            states.append(d.snapshot())
        self.assertEqual([e.kind for e in es],["initial_break","BOS","CHoCH"])
        self.assertEqual([e.direction for e in es],["bullish","bullish","bearish"])
        self.assertEqual(es[0].protection.price_units,100)
        self.assertEqual(es[1].protection.price_units,118)
        self.assertEqual(es[2].level,es[1].protection)
        self.assertIsNone(states[-1]["strong"])
        self.assertEqual(states[-1]["phase"],"transition")

    def test_wick_and_touch_not_break(self):
        bs,batches=sequence();d=InternalStructure("15m")
        for i,b in enumerate(bs[:3]): d.update(b,batches.get(i,()))
        self.assertEqual(d.update(bar(3,130,101,120),()),())
        self.assertEqual(d.snapshot()["targets"]["high"]["price_units"],120)
        self.assertEqual(d.update(bar(4,135,102,121),())[0].kind,"initial_break")
        self.assertEqual(d.update(bar(5,122,80,100),()),()) # touches protected low at close
        self.assertEqual(d.update(bar(6,123,85,99),())[0].kind,"CHoCH")

    def test_newly_broken_swing_not_reused(self):
        d=InternalStructure("15m"); a,b,c=bar(0,110,90,100),bar(1,120,95,110),bar(2,125,100,124)
        d.update(a,()); d.update(b,())
        self.assertEqual(d.update(c,(swing(b,"high",c),)),())
        self.assertIn("swing_already_close_broken",d.snapshot()["diagnostics"])
        self.assertEqual(d.update(bar(3,130,101,126),()),())
        self.assertFalse(d.snapshot()["targets"])

    def test_frozen_target_survives_new_swing(self):
        d=InternalStructure("15m")
        bs=[bar(i,*v) for i,v in enumerate([(110,90,100),(120,95,110),(115,100,108),(118,101,117),(116,102,110),(125,103,124)])]
        for i,b in enumerate(bs):
            ss={2:(swing(bs[1],"high",b),),3:(swing(bs[2],"low",b),),4:(swing(bs[3],"high",b),)}.get(i,())
            es=d.update(b,ss)
        self.assertEqual(es[0].level.price_units,120)

    def test_gap_clears_protection(self):
        bs,batches=sequence();d=InternalStructure("15m")
        for i,b in enumerate(bs[:4]):d.update(b,batches.get(i,()))
        self.assertIsNotNone(d.snapshot()["strong"])
        self.assertEqual(d.update(bar(6,125,80,85),()),())
        self.assertIsNone(d.snapshot()["strong"])
        self.assertEqual(d.snapshot()["segment"],2)

    def test_future_or_invalid_swing_rejected(self):
        bs,batches=sequence(); d=InternalStructure("15m")
        d.update(bs[0],());d.update(bs[1],())
        with self.assertRaises(ValueError):d.update(bs[2],(replace(batches[2][0],available_at_ms=bs[3].available_at_ms),))

    def test_four_hour_boundary(self):
        bs,batches=sequence("4h");d=InternalStructure("4h")
        for i,b in enumerate(bs[:4]):es=d.update(b,batches.get(i,()))
        self.assertEqual(es[0].confirmed_at_ms,4*WIDTHS["4h"])

    def test_minute_two_same_close_no_double_break(self):
        d=InternalStudy("15m","minute_pw")
        d.update(bar(0,100,80,90));d.update(bar(1,120,95,110))
        b,rows=outside(2,8,2);d.read_minutes=lambda *_:rows
        ss,es,state=d.update(b)
        self.assertEqual(len(ss),2);self.assertEqual(es,())
        self.assertEqual(state["phase"],"unresolved")
        self.assertEqual(d.update(bar(3,131,90,100))[1],())

    def test_transition_establishes_protection_only_on_later_break(self):
        bs,batches=sequence();d=InternalStructure("15m")
        for i,b in enumerate(bs[:10]):d.update(b,batches.get(i,()))
        self.assertEqual(d.snapshot()["phase"],"transition")
        self.assertIsNone(d.snapshot()["strong"])
        e,=d.update(bs[10],())
        self.assertEqual((e.kind,e.direction,e.protection.price_units),("BOS","bearish",125))

    def test_transition_reestablishment_not_fake_choch(self):
        bs,batches=sequence();d=InternalStructure("15m")
        for i,b in enumerate(bs[:10]):d.update(b,batches.get(i,()))
        e,=d.update(bar(10,151,100,150),())
        self.assertEqual((e.kind,e.direction,e.protection.price_units),("initial_break","bullish",90))

    def test_prefix_and_mirror_random(self):
        rng=random.Random(99)
        for _ in range(40):
            bs=[bar(i,h:=rng.randrange(120,240),l:=rng.randrange(20,h),rng.randrange(l,h+1)) for i in range(100)]
            def run(bars):
                d=InternalStudy("15m")
                return [d.update(b) for b in bars]
            full=run(bs)
            self.assertEqual(run(bs[:57]),full[:57])
            mirrored=[replace(b,open_units=300-b.open_units,close_units=300-b.close_units,
                       high_units=300-b.low_units,low_units=300-b.high_units,
                       high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
            m=run(mirrored)
            for (_,a,_),(_,b,_) in zip(full,m):
                self.assertEqual([(e.kind,e.direction,e.level.price_units,e.confirmed_at_ms) for e in a],
                                 [(e.kind,"bearish" if e.direction=="bullish" else "bullish",300-e.level.price_units,e.confirmed_at_ms) for e in b])


class IntegrationTests(unittest.TestCase):
    def test_audit_and_prefix_view(self):
        from types import SimpleNamespace
        from research_poc.smc.internal_audit import evaluate
        from research_poc.smc.internal_study import collect, render
        bs=[bar(i,*v) for i,v in enumerate([(100,80,90),(120,95,110),(110,90,100),(125,100,124),
             (140,115,135),(135,110,125),(150,118,145),(145,85,88)])]
        rows=[dict(is_closed=True,is_complete=b.complete,open_time_ms=b.open_ms,available_at_ms=b.available_at_ms,
                   open_price_units=b.open_units,high_price_units=b.high_units,low_price_units=b.low_units,
                   close_price_units=b.close_units,high_source_ms=b.high_source_ms,low_source_ms=b.low_source_ms,
                   trade_count=b.trade_count) for b in bs]
        def query(tf,**kw):
            page=[r for r in rows if r['available_at_ms']<=kw['as_of_ms'] and (kw['cursor_ms'] is None or r['open_time_ms']>kw['cursor_ms'])]
            return {'rows':page[:3],'has_more':len(page)>3,'next_cursor_ms':page[2]['open_time_ms'] if len(page)>3 else None}
        view=SimpleNamespace(store=SimpleNamespace(cutoff=bs[-1].available_at_ms,canonical_key='c',derived_key='d',query=query),status='pending')
        audit=evaluate(bs,{'previous_wick':InternalStudy('15m')})
        self.assertTrue(audit['invariants_pass'])
        end=bs[-1].available_at_ms;start=bs[3].open_ms
        full=collect(view,'15m',0,end);short=collect(view,'15m',start,end)
        f=full['methods']['previous_wick'];s=short['methods']['previous_wick']
        self.assertEqual(s['states'],{k:v for k,v in f['states'].items() if int(k)>=start})
        self.assertEqual(s['events'],[e for e in f['events'] if e['confirmed_at_ms']>start])
        self.assertNotIn('__DATA__',render(short))
        self.assertFalse(short['research_accepted'])
