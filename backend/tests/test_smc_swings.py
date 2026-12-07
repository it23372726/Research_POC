import unittest
from research_poc.engine.contracts import CompletedCandle, M15, H4
from research_poc.smc.swings import SwingStudy, classify


def bar(i, hi, lo=None, close=None, *, tf="15m", complete=True, trades=1):
    w = M15 if tf == "15m" else H4
    lo = hi - 10 if lo is None else lo
    close = (hi + lo) // 2 if close is None else close
    return CompletedCandle(tf, i*w, (i+1)*w, close, hi, lo, close,
                           i*w+60000, i*w, trades, complete)


def run(bars, method="three_bar"):
    d = SwingStudy(bars[0].timeframe, method)
    return [e for b in bars for e in d.update(b)]


class SwingTests(unittest.TestCase):
    def test_right_candle_confirmation(self):
        bars = [bar(0, 100), bar(1, 130), bar(2, 110)]
        d = SwingStudy("15m")
        self.assertEqual(d.update(bars[0]), ())
        self.assertEqual(d.update(bars[1]), ())
        e, = d.update(bars[2])
        self.assertEqual((e.label, e.origin_ms, e.source_minute_ms, e.available_at_ms),
                         ("STH", M15, M15+60000, 3*M15))

    def test_hierarchy_confirmation(self):
        bars = [bar(i, v) for i, v in enumerate([100, 120, 100, 150, 100, 130, 100])]
        e, = [e for e in run(bars) if e.rank == 2 and e.side == "high"]
        self.assertEqual((e.label, e.origin_ms, e.available_at_ms), ("ITH", 3*M15, 7*M15))

    def test_third_rank(self):
        values = [100]
        for v in [120, 150, 130, 180, 140, 160, 125]:
            values.extend([v, 100])
        e, = [e for e in run([bar(i,v) for i,v in enumerate(values)]) if e.rank == 3 and e.side == "high"]
        self.assertEqual((e.price_units, e.available_at_ms), (180, 15*M15))

    def test_close_variant_waits(self):
        bars = [bar(0,100),bar(1,130,100),bar(2,120,105,110),bar(3,110,90,95)]
        self.assertFalse(any(e.side == "high" for e in run(bars[:3], "close_confirmed")))
        e, = [e for e in run(bars,"close_confirmed") if e.side == "high"]
        self.assertEqual((e.origin_ms,e.available_at_ms),(M15,4*M15))

    def test_extension_cancels_pending(self):
        bars = [bar(0,100),bar(1,130,100),bar(2,120,105,110),bar(3,140,90,95)]
        self.assertFalse(any(e.side == "high" for e in run(bars,"close_confirmed")))

    def test_ties_and_classification(self):
        self.assertFalse(any(e.side == "high" for e in run([bar(0,100),bar(1,120),bar(2,120),bar(3,100)])))
        self.assertEqual(classify("high",120,120),"EQH")
        self.assertEqual(classify("low",100,100),"EQL")
        self.assertEqual(classify("low",101,100),"HL")
        self.assertEqual(classify("high",101,100),"HH")
        self.assertEqual(classify("low",99,100),"LL")
        self.assertEqual(classify("high",99,100),"LH")

    def test_dual_extreme(self):
        bars = [bar(0,110,100),bar(1,130,80),bar(2,115,95)]
        self.assertEqual({e.side for e in run(bars)}, {"high","low"})

    def test_discontinuities(self):
        for middle in (bar(2,100,complete=False),bar(2,100,trades=0),bar(3,100)):
            bars = [bar(0,100),bar(1,130),middle]
            self.assertEqual(run(bars), [])

    def test_prefix_invariance(self):
        bars = [bar(i,v) for i,v in enumerate([100,120,100,150,110,130,100,160,90,120,95])]
        for method in ("three_bar","close_confirmed"):
            all_events = run(bars,method)
            for n in range(1,len(bars)+1):
                self.assertEqual(run(bars[:n],method),[e for e in all_events if e.available_at_ms<=n*M15])

    def test_four_hour_clock(self):
        e, = run([bar(i,v,tf="4h") for i,v in enumerate([100,130,110])])
        self.assertEqual((e.timeframe,e.available_at_ms),("4h",3*H4))

    def test_order_and_timeframe(self):
        d=SwingStudy("15m")
        d.update(bar(1,100))
        with self.assertRaises(ValueError): d.update(bar(1,100))
        with self.assertRaises(ValueError): d.update(bar(2,100,tf="4h"))

    def test_mirror(self):
        bars = [bar(i,v) for i,v in enumerate([100,120,100,150,110,130,100])]
        mirrored=[bar(i,300-b.low_units,300-b.high_units,300-b.close_units) for i,b in enumerate(bars)]
        for method in ("three_bar","close_confirmed"):
            a=sorted((e.rank,e.side,e.origin_ms,e.available_at_ms,e.price_units) for e in run(bars,method))
            b=sorted((e.rank,"low" if e.side=="high" else "high",e.origin_ms,e.available_at_ms,300-e.price_units) for e in run(mirrored,method))
            self.assertEqual(a,b)


class ReportTests(unittest.TestCase):
    def test_prefix_pagination_and_display_filter(self):
        from research_poc.smc.study import collect, render
        from types import SimpleNamespace
        bars = [bar(i, v) for i,v in enumerate([100,120,100,150,100,130,100])]
        def row(b):
            return {"is_closed":True,"is_complete":b.complete,"open_time_ms":b.open_ms,
                    "available_at_ms":b.available_at_ms,"open_price_units":b.open_units,
                    "high_price_units":b.high_units,"low_price_units":b.low_units,"close_price_units":b.close_units,
                    "high_source_ms":b.high_source_ms,"low_source_ms":b.low_source_ms,"trade_count":b.trade_count}
        def query(tf, **kw):
            rs=[row(b) for b in bars if b.available_at_ms<=kw['as_of_ms'] and (kw['cursor_ms'] is None or b.open_ms>kw['cursor_ms'])]
            return {"rows":rs[:3],"has_more":len(rs)>3,"next_cursor_ms":rs[2]['open_time_ms'] if len(rs)>3 else None}
        view=SimpleNamespace(store=SimpleNamespace(query=query,cutoff=7*M15,canonical_key='c',derived_key='d'),status='pending')
        data=collect(view,'15m',3*M15,7*M15)
        self.assertEqual(len(data['rows']),4)
        self.assertEqual([e['label'] for e in data['events']['three_bar'] if e['rank']==2],['ITH'])
        self.assertNotIn('__DATA__',render(data))
        self.assertFalse(data['research_accepted'])
        with self.assertRaises(ValueError): collect(view,'15m',1,7*M15)
