import unittest
from dataclasses import replace
from types import SimpleNamespace
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.external import ExternalStructure


def bar(i, h, l, c, tf='15m', complete=True):
    w = WIDTHS[tf]
    return CompletedCandle(tf,i*w,(i+1)*w,c,h,l,c,i*w+60000,i*w,1,complete)


def swing(b, side, trigger, method='previous_wick'):
    return SimpleNamespace(timeframe=b.timeframe,method=method,rank=1,segment=1,side=side,
        price_units=getattr(b,side+'_units'),origin_ms=b.open_ms,source_minute_ms=getattr(b,side+'_source_ms'),
        available_at_ms=trigger.available_at_ms)


def fixture(tf='15m',method='previous_wick'):
    vals=[(110,90,100),(120,95,110),(115,100,108),(125,104,124),
          (140,115,135),(135,120,125),(150,125,145),(145,118,119),
          (149,112,130),(151,117,150),(153,115,152),(160,140,155),
          (150,110,111),(145,120,130),(165,130,161)]
    bs=[bar(i,*v,tf=tf) for i,v in enumerate(vals)]
    batches={2:(swing(bs[1],'high',bs[2],method),),3:(swing(bs[2],'low',bs[3],method),),
             5:(swing(bs[4],'high',bs[5],method),),6:(swing(bs[5],'low',bs[6],method),)}
    return bs,batches


def run(bs,batches,method='previous_wick'):
    d=ExternalStructure(bs[0].timeframe,method)
    return [(d.update(b,batches.get(i,())),d.snapshot()) for i,b in enumerate(bs)]


class ExternalTests(unittest.TestCase):
    def test_external_cycle(self):
        bs,ss=fixture(); out=run(bs,ss)
        es=[e for events,_ in out for e in events]
        self.assertEqual([e.kind for e in es],['initial_break','BOS','CHoCH','CHoCH'])
        self.assertEqual([e.direction for e in es],['bullish','bullish','bearish','bullish'])
        self.assertEqual([e.level.price_units for e in es],[120,150,112,160])
        self.assertEqual([e.protection.price_units for e in es],[100,112,160,110])
        self.assertEqual(out[7][1]['weak']['price_units'],150)
        self.assertEqual(out[7][1]['weak_evidence']['reference']['price_units'],120)
        self.assertEqual(out[7][1]['strong']['price_units'],100)
        self.assertIsNone(out[10][1]['weak'])
        self.assertEqual(out[12][1]['phase'],'transition')

    def test_no_same_close_break_and_wick_touch(self):
        bs,ss=fixture();out=run(bs,ss)
        self.assertFalse(out[7][0]);self.assertFalse(out[9][0]);self.assertEqual(out[9][1]['weak']['price_units'],150)
        self.assertEqual(out[10][0][0].kind,'BOS')
        self.assertEqual(out[10][0][0].level.qualified_at_ms,bs[7].available_at_ms)

    def test_mirror_and_prefix(self):
        bs,ss=fixture(); full=run(bs,ss)
        self.assertEqual(run(bs[:9],ss),full[:9])
        ms=[replace(b,open_units=300-b.open_units,close_units=300-b.close_units,high_units=300-b.low_units,low_units=300-b.high_units,high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
        mss={i:tuple(swing(ms[s.origin_ms//WIDTHS['15m']],'low' if s.side=='high' else 'high',ms[i]) for s in v) for i,v in ss.items()}
        for (a,_),(b,_) in zip(full,run(ms,mss)):
            self.assertEqual([(e.kind,e.level.price_units,e.protection.price_units) for e in a],[(e.kind,300-e.level.price_units,300-e.protection.price_units) for e in b])

    def test_timeframe_and_detector(self):
        bs,ss=fixture('4h','minute_pw'); out=run(bs,ss,'minute_pw')
        self.assertEqual(out[10][0][0].confirmed_at_ms,11*WIDTHS['4h'])

    def test_gap(self):
        bs,ss=fixture();d=ExternalStructure('15m')
        for i,b in enumerate(bs[:8]):d.update(b,ss.get(i,()))
        self.assertIsNotNone(d.strong)
        self.assertEqual(d.update(bar(20,130,80,85),()),())
        self.assertIsNone(d.strong);self.assertIsNone(d.direction);self.assertEqual(d.segment,2)

    def test_invalid_swing_rejected(self):
        bs,ss=fixture();d=ExternalStructure('15m');d.update(bs[0],());d.update(bs[1],())
        s=ss[2][0];s.price_units+=1
        with self.assertRaises(ValueError):d.update(bs[2],(s,))

    def test_no_protection_from_wick_only(self):
        bs,ss=fixture();d=ExternalStructure('15m')
        for i,b in enumerate(bs[:4]):d.update(b,ss.get(i,()))
        old=d.strong
        self.assertEqual(d.update(bar(4,130,85,110),()),())
        self.assertEqual(d.strong,old)

    def test_no_bootstrap_repeated(self):
        bs,ss=fixture();events=[e for es,_ in run(bs,ss) for e in es]
        self.assertEqual(sum(e.kind=='initial_break' for e in events),1)
