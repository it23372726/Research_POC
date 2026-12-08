import unittest
from dataclasses import replace
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.hierarchy import SelectedTurn
from research_poc.smc.hierarchy_external import HierarchyExternal


def fixture(tf='15m'):
    w = WIDTHS[tf]
    values = [(110,90,100),(120,95,110),(115,100,108),(125,104,124),
              (160,125,150),(150,130,140),(145,120,130),(140,122,135),
              (146,125,140),(149,128,148),(150,110,115),(140,105,110),(155,112,154)]
    bars = [CompletedCandle(tf,i*w,(i+1)*w,c,h,l,c,i*w+60000,i*w,1,True) for i,(h,l,c) in enumerate(values)]
    def swing(i,side,j):
        b=bars[i];source=getattr(b,side+'_source_ms')
        return SelectedTurn(tf,'previous_wick',1,2,side,getattr(b,side+'_units'),b.open_ms,source,bars[j].available_at_ms,'H' if side=='high' else 'L',bars[j].available_at_ms,False,None,source)
    return bars,{2:(swing(1,'high',2),),3:(swing(2,'low',3),),5:(swing(4,'high',5),),7:(swing(6,'low',7),),8:(swing(7,'high',8),)}


def run(bars,batches):
    d=HierarchyExternal(bars[0].timeframe,'previous_wick',2)
    return [(d.update(b,batches.get(i,())),d.snapshot()) for i,b in enumerate(bars)]


class ExternalHierarchyTests(unittest.TestCase):
    def test_new_target_inside_old_range(self):
        bs,ss=fixture();out=run(bs,ss)
        self.assertEqual(out[5][1]['weak']['price_units'],160)
        self.assertEqual(out[8][1]['weak']['price_units'],140)
        self.assertEqual(out[8][1]['strong']['price_units'],100)
        es=[e for events,_ in out for e in events]
        self.assertEqual([e.kind for e in es],['initial_break','BOS','CHoCH','CHoCH'])
        self.assertEqual([e.level.price_units for e in es],[120,140,125,150])
        self.assertEqual([e.protection.price_units for e in es],[100,125,150,105])

    def test_wick_and_touch_do_not_break(self):
        bs,ss=fixture();d=HierarchyExternal('15m','previous_wick',2)
        for i,b in enumerate(bs[:9]):d.update(b,ss.get(i,()))
        self.assertEqual(d.update(replace(bs[9],close_units=140,open_units=140),()),())
        self.assertEqual(d.weak.price_units,140)

    def test_same_close_and_bridge_not_eligible(self):
        bs,ss=fixture();d=HierarchyExternal('15m','previous_wick',2)
        for i,b in enumerate(bs[:5]):d.update(b,ss.get(i,()))
        s=replace(ss[5][0],bridge=True,rank=0)
        self.assertEqual(d.update(bs[5],(s,)),())
        self.assertIsNone(d.weak)

    def test_mirror_prefix_and_4h(self):
        bs,ss=fixture('4h');full=run(bs,ss)
        self.assertEqual(run(bs[:9],ss),full[:9])
        ms=[replace(b,open_units=300-b.open_units,close_units=300-b.close_units,high_units=300-b.low_units,low_units=300-b.high_units,high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bs]
        batches={i:tuple(replace(s,side='low' if s.side=='high' else 'high',price_units=300-s.price_units) for s in v) for i,v in ss.items()}
        for (a,_),(b,_) in zip(full,run(ms,batches)):
            self.assertEqual([(e.kind,e.level.price_units,e.protection.price_units,e.confirmed_at_ms) for e in a],[(e.kind,300-e.level.price_units,300-e.protection.price_units,e.confirmed_at_ms) for e in b])
        self.assertEqual(full[3][0][0].confirmed_at_ms,4*WIDTHS['4h'])

    def test_discontinuity_and_invalid_evidence(self):
        bs,ss=fixture();d=HierarchyExternal('15m','previous_wick',2)
        for i,b in enumerate(bs[:4]):d.update(b,ss.get(i,()))
        self.assertEqual(d.update(bs[6],()),())
        self.assertIsNone(d.strong)
        d=HierarchyExternal('15m','previous_wick',2);d.update(bs[0],());d.update(bs[1],())
        with self.assertRaises(ValueError):d.update(bs[2],(replace(ss[2][0],price_units=121),))
