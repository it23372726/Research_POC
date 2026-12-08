import random
import unittest
from dataclasses import replace
from research_poc.smc.internal_responsive import ResponsiveInternal, ResponsiveStudy
from research_poc.smc.responsive_audit import evaluate
from research_poc.smc.internal import InternalStructure
from test_smc_internal import bar, swing
from test_smc_minute_pw import outside


def fixture(tf='15m'):
    # The first high of 200 is never close broken. Internal cycles occur below it.
    vs=[(110,80,100),(200,95,140),(145,100,120),(150,110,140),
        (140,105,115),(155,120,151),(147,122,135),(145,95,100),
        (130,98,120),(137,105,135),(134,90,92),(140,100,138)]
    bs=[bar(i,*v,tf=tf) for i,v in enumerate(vs)]
    ss={2:(swing(bs[1],'high',bs[2]),),3:(swing(bs[2],'low',bs[3]),),
        4:(swing(bs[3],'high',bs[4]),),5:(swing(bs[4],'low',bs[5]),),
        6:(swing(bs[5],'high',bs[6]),),8:(swing(bs[7],'low',bs[8]),),
        10:(swing(bs[9],'high',bs[10]),),11:(swing(bs[10],'low',bs[11]),)}
    return bs,ss


class ResponsiveTests(unittest.TestCase):
    def test_nested_cycles_and_no_hidden_flips(self):
        bs,ss=fixture();d=ResponsiveInternal('15m');es=[]
        for i,b in enumerate(bs):es.extend(d.update(b,ss.get(i,())))
        self.assertEqual([(e.kind,e.direction,e.level.price_units) for e in es], [
            ('initial_break','bullish',150),('CHoCH','bearish',105),('BOS','bearish',95),('CHoCH','bullish',137)])
        self.assertTrue(all(e.protection is None for e in es))
        self.assertEqual(d.snapshot()['direction'],'bullish')

    def test_prior_reference_only_and_single_consumption(self):
        d=ResponsiveInternal('15m');a,b,c=[bar(i,*v) for i,v in enumerate([(120,90,100),(125,95,124),(130,100,126)])]
        d.update(a,());self.assertEqual(d.update(b,(swing(a,'high',b),)),())
        self.assertFalse(d.snapshot()['targets']);self.assertEqual(d.update(c,()),())

    def test_wick_touch_close_and_no_duplicate(self):
        bs=[bar(i,*v) for i,v in enumerate([(120,90,100),(115,95,110),(130,95,120),(131,100,121),(132,110,129)])]
        d=ResponsiveInternal('15m');d.update(bs[0],());d.update(bs[1],(swing(bs[0],'high',bs[1]),))
        self.assertEqual(d.update(bs[2],()),());e,=d.update(bs[3],());self.assertEqual(e.kind,'initial_break')
        self.assertEqual(d.update(bs[4],()),())

    def test_discontinuity_no_fake_choch(self):
        bs,ss=fixture();d=ResponsiveInternal('15m')
        for i,b in enumerate(bs[:6]):d.update(b,ss.get(i,()))
        self.assertEqual(d.snapshot()['direction'],'bullish')
        self.assertEqual(d.update(bar(10,120,80,90),()),())
        self.assertIsNone(d.snapshot()['direction']);self.assertEqual(d.segment,2)

    def test_future_wrong_source_rejected(self):
        for bad in ('future','price'):
            bs,ss=fixture();d=ResponsiveInternal('15m');d.update(bs[0],());d.update(bs[1],())
            s=ss[2][0];s=replace(s,available_at_ms=s.available_at_ms+900000) if bad=='future' else replace(s,price_units=s.price_units+1)
            with self.assertRaises(ValueError):d.update(bs[2],(s,))

    def test_minute_two_swings_same_close(self):
        d=ResponsiveStudy('15m','minute_pw');d.update(bar(0,100,80,90));d.update(bar(1,120,95,110))
        b,rows=outside(2,8,2);d.read_minutes=lambda *_:rows
        ss,es,state=d.update(b);self.assertEqual(len(ss),2);self.assertEqual(es,());self.assertIsNone(state['direction'])
        self.assertEqual(set(state['targets']),{'high','low'})
        self.assertEqual(d.update(bar(3,131,90,125))[1][0].kind,'initial_break')

    def test_four_hour_close(self):
        bs,ss=fixture('4h');d=ResponsiveInternal('4h');es=[]
        for i,b in enumerate(bs):es.extend(d.update(b,ss.get(i,())))
        self.assertEqual(es[0].confirmed_at_ms,6*14400000)
        self.assertEqual(es[0].level.price_units,150)

    def test_prefix_mirror_and_audit(self):
        rng=random.Random(417)
        for _ in range(20):
            bs=[bar(i,h:=rng.randrange(120,240),l:=rng.randrange(20,h),rng.randrange(l,h+1)) for i in range(120)]
            def run(bars):
                d=ResponsiveStudy('15m');return [d.update(b) for b in bars]
            full=run(bs);self.assertEqual(run(bs[:60]),full[:60])
            ms=[replace(b,open_units=300-b.open_units,close_units=300-b.close_units,high_units=300-b.low_units,
                        low_units=300-b.high_units,high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
            for (_,a,_),(_,b,_) in zip(full,run(ms)):
                self.assertEqual([(e.kind,e.direction,e.level.price_units) for e in a],[(e.kind,'bearish' if e.direction=='bullish' else 'bullish',300-e.level.price_units) for e in b])
            self.assertTrue(evaluate(bs,{'previous_wick':ResponsiveStudy('15m')})['invariants_pass'])

    def test_report_prefix_and_policy(self):
        from types import SimpleNamespace
        from research_poc.smc.internal_study import collect,render
        bs,_=fixture(); rows=[dict(is_closed=True,is_complete=b.complete,open_time_ms=b.open_ms,available_at_ms=b.available_at_ms,
            open_price_units=b.open_units,high_price_units=b.high_units,low_price_units=b.low_units,close_price_units=b.close_units,
            high_source_ms=b.high_source_ms,low_source_ms=b.low_source_ms,trade_count=b.trade_count) for b in bs]
        def query(tf,**kw):
            page=[r for r in rows if r['available_at_ms']<=kw['as_of_ms'] and (kw['cursor_ms'] is None or r['open_time_ms']>kw['cursor_ms'])]
            return {'rows':page[:3],'has_more':len(page)>3,'next_cursor_ms':page[2]['open_time_ms'] if len(page)>3 else None}
        end=bs[-1].available_at_ms;view=SimpleNamespace(store=SimpleNamespace(cutoff=end,canonical_key='c',derived_key='d',query=query),status='pending')
        full=collect(view,'15m',0,end,responsive=True); start=bs[4].open_ms;sub=collect(view,'15m',start,end,responsive=True)
        self.assertEqual(sub['version'],2);self.assertFalse(sub['research_accepted']);self.assertNotIn('__DATA__',render(sub))
        self.assertEqual(sub['methods']['previous_wick']['states'],{k:v for k,v in full['methods']['previous_wick']['states'].items() if int(k)>=start})
