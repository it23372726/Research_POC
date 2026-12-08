import random
import unittest
from dataclasses import replace
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.hierarchy import Hierarchy
from research_poc.smc.swings import Swing


def fixture(highs, lows, tf='15m', method='previous_wick'):
    w = WIDTHS[tf]
    values = [(side, price) for pair in zip(highs, lows) for side, price in zip(('high', 'low'), pair)]
    bars, batches = [], {}
    for i, (side, price) in enumerate(values):
        hi, lo = (price, price-5) if side == 'high' else (price+5, price)
        bars.append(CompletedCandle(tf, i*w, (i+1)*w, lo, hi, lo, lo, i*w+60000, i*w, 1, True))
        batches[i+1] = (Swing(tf, method, 1, 1, side, price, i*w, i*w+(60000 if side=='high' else 0), (i+2)*w, 'H' if side=='high' else 'L'),)
    i = len(values)
    bars.append(CompletedCandle(tf, i*w, (i+1)*w, 100, 110, 90, 100, i*w+60000, i*w, 1, True))
    return bars, batches


def run(bars, batches, rank=2, method='previous_wick'):
    d = Hierarchy(bars[0].timeframe, method, rank)
    return [d.update(b, batches.get(i, ())) for i, b in enumerate(bars)], d


class HierarchyTests(unittest.TestCase):
    def test_exact_rank_and_bridged_alternation(self):
        bars, batches = fixture([110,150,120,160,130,155,120], [90,95,100,105,110,115,120])
        rows, d = run(bars, batches)
        ranked = [s for r,_ in rows for s in r]
        selected = [s for _,ss in rows for s in ss]
        self.assertEqual([(s.side,s.price_units) for s in ranked], [('high',150),('high',160),('high',155)])
        self.assertEqual([(s.side,s.price_units) for s in selected], [('high',150),('low',95),('high',160),('low',105),('high',155)])
        self.assertEqual([s.bridge for s in selected], [False,True,False,True,False])
        self.assertTrue(all(s.evidence_at_ms <= s.available_at_ms for s in selected))
        self.assertEqual(selected[1].right_anchor_ms,selected[2].source_minute_ms)
        self.assertEqual(selected[1].available_at_ms,selected[2].available_at_ms)
        self.assertEqual(selected[1].rank,1)
        self.assertEqual(d.snapshot()['pending'],0)

    def test_rank_three_recursive(self):
        bars,batches=fixture([110,150,120,180,130,160,120,190,130,155,110], [90,80,90,70,90,75,90,60,90,80,90])
        rows,_=run(bars,batches,3)
        ranked=[s for r,_ in rows for s in r]
        self.assertEqual([s.price_units for s in ranked if s.side=='high'],[180,190])
        self.assertTrue(all(s.rank==3 for s in ranked))

    def test_equality_is_not_promotion(self):
        bars,batches=fixture([110,150,150,120], [90,90,90,90])
        rows,_=run(bars,batches)
        self.assertFalse(any(r or s for r,s in rows))

    def test_prefix_and_mirror(self):
        rng=random.Random(971)
        for rank in (2,3):
            for _ in range(30):
                bars,batches=fixture([rng.randrange(120,220) for _ in range(80)],[rng.randrange(30,100) for _ in range(80)])
                full,_=run(bars,batches,rank)
                for n in (10,40,99):self.assertEqual(run(bars[:n],batches,rank)[0],full[:n])
                mirrored=[replace(b,open_units=300-b.open_units,close_units=300-b.close_units,high_units=300-b.low_units,low_units=300-b.high_units,high_source_ms=b.low_source_ms,low_source_ms=b.high_source_ms) for b in bars]
                ms={i:tuple(replace(s,side='low' if s.side=='high' else 'high',price_units=300-s.price_units) for s in ss) for i,ss in batches.items()}
                m,_=run(mirrored,ms,rank)
                for (ar,as_),(br,bs) in zip(full,m):
                    for a,b in ((ar,br),(as_,bs)):
                        self.assertEqual([(s.side,s.price_units,s.source_minute_ms,s.available_at_ms) for s in a], [('low' if s.side=='high' else 'high',300-s.price_units,s.source_minute_ms,s.available_at_ms) for s in b])
                selected=[s for _,ss in full for s in ss]
                for a,b in zip(selected,selected[1:]):
                    self.assertTrue(Hierarchy._valid_leg(a,b))

    def test_gap_and_future_input(self):
        bars,batches=fixture([110,150,120,160],[90,95,100,105]);_,d=run(bars[:6],batches)
        b=replace(bars[6],open_ms=bars[6].open_ms+2*WIDTHS['15m'],available_at_ms=bars[6].available_at_ms+2*WIDTHS['15m'],
                  high_source_ms=bars[6].high_source_ms+2*WIDTHS['15m'],
                  low_source_ms=bars[6].low_source_ms+2*WIDTHS['15m'])
        self.assertEqual(d.update(b,()),((),()))
        self.assertEqual(d.segment,2);self.assertIsNone(d.last_turn)
        d=Hierarchy('15m','previous_wick',2);d.update(bars[0],())
        with self.assertRaises(ValueError):d.update(bars[1],(replace(batches[1][0],available_at_ms=bars[2].available_at_ms),))

    def test_missing_base_bridge_uses_actual_extreme(self):
        bars,batches=fixture([110,150,120,160,130,155,120],[90,95,100,105,110,115,120],method='three_bar')
        # remove the lows inside the first two ranked highs; retain later low stream for watermark
        batches={i:ss for i,ss in batches.items() if not (ss[0].side=='low' and 3<=i<=7)}
        rows,_=run(bars,batches,method='three_bar')
        ranked=[s for r,_ in rows for s in r];selected=[s for _,ss in rows for s in ss]
        self.assertEqual(len(ranked),3)
        fallback=[s for s in selected if s.bridge and s.rank==0]
        self.assertTrue(fallback)
        for s in fallback:
            b=bars[s.origin_ms//WIDTHS['15m']]
            self.assertEqual(s.price_units,getattr(b,s.side+'_units'))
            self.assertEqual(s.source_minute_ms,getattr(b,s.side+'_source_ms'))
            self.assertEqual(s.evidence_at_ms,b.available_at_ms)
        self.assertTrue(all(Hierarchy._valid_leg(a,b) for a,b in zip(selected,selected[1:])))

    def test_4h_availability(self):
        bars,batches=fixture([110,150,120,160],[90,95,100,105],tf='4h',method='minute_pw')
        rows,_=run(bars,batches,method='minute_pw')
        for bar,(ranked,selected) in zip(bars,rows):
            self.assertTrue(all(s.available_at_ms==bar.available_at_ms for s in (*ranked,*selected)))

    def test_late_opposite_rank_waits_for_safe_order(self):
        bars,batches=fixture([110,150,120,160,130,155,120],[90,95,100,105,110,115,120],method='three_bar')
        batches={i:ss for i,ss in batches.items() if not (ss[0].side=='low' and 3<=i<=7)}
        rows,_=run(bars,batches,method='three_bar')
        self.assertEqual([s.price_units for s in rows[5][0]],[150])
        self.assertEqual(rows[5][1],())
        self.assertTrue(any(s.price_units==150 for _,ss in rows[6:] for s in ss))

    def test_same_minute_dual_rank_is_not_ordered(self):
        w=WIDTHS['15m'];d=Hierarchy('15m','three_bar',2)
        values=[(110,80),(140,60),(120,90),(125,85)]
        bars=[CompletedCandle('15m',i*w,(i+1)*w,l,h,l,l,i*w,i*w,1,True) for i,(h,l) in enumerate(values)]
        for i,b in enumerate(bars):
            ss=() if i==0 else tuple(Swing('15m','three_bar',1,1,side,getattr(bars[i-1],side+'_units'),(i-1)*w,(i-1)*w,b.available_at_ms,'H' if side=='high' else 'L') for side in ('high','low'))
            ranked,selected=d.update(b,ss)
        self.assertEqual({s.side for s in ranked},{'high','low'})
        self.assertEqual(selected,())
        self.assertIn('same_minute_ranked_ambiguity',d.snapshot()['diagnostics'])
