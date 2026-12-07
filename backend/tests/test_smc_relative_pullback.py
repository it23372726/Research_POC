import random
import unittest
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.pullback import PullbackStudy
from research_poc.smc.relative_pullback import METHODS, RelativePullbackStudy


def bar(i, hi, lo, close=None, *, tf="15m", complete=True, trades=1):
    w = WIDTHS[tf]
    c = (hi + lo) // 2 if close is None else close
    return CompletedCandle(tf, i*w, (i+1)*w, c, hi, lo, c,
                           i*w+60000, i*w, trades, complete)


def run(bars, method="previous_wick"):
    d = RelativePullbackStudy(bars[0].timeframe, method)
    return [e for b in bars for e in d.update(b)]


class RelativeTests(unittest.TestCase):
    def test_large_wick_no_anchor_lock(self):
        bars = [bar(0,100,80),bar(1,200,80),bar(2,140,120),bar(3,135,115),
                bar(4,150,125),bar(5,145,121),bar(6,130,110),bar(7,142,120)]
        old=PullbackStudy("15m")
        self.assertEqual([e for b in bars for e in old.update(b)], [])
        es=run(bars)
        self.assertEqual([(e.side,e.price_units) for e in es],
                         [("high",200),("low",115),("high",150),("low",110)])
        self.assertEqual((es[0].reference_open_ms,es[0].pullback_price_units,es[0].trigger_open_ms),
                         (bars[2].open_ms,120,bars[3].open_ms))

    def test_close_requires_strict_close(self):
        bars=[bar(0,100,80),bar(1,200,80),bar(2,140,120),bar(3,138,115,120),bar(4,137,110,114)]
        self.assertEqual(run(bars,"previous_wick")[0].trigger_open_ms,bars[3].open_ms)
        e,=run(bars,"previous_close")
        self.assertEqual(e.trigger_open_ms,bars[4].open_ms)

    def test_opposite_extreme_precedes_confirmation(self):
        bars=[bar(0,100,80),bar(1,200,80),bar(2,140,100),bar(3,160,130),bar(4,150,120),bar(5,165,140)]
        es=run(bars)
        self.assertEqual([(e.side,e.price_units,e.origin_ms) for e in es],
                         [("high",200,bars[1].open_ms),("low",100,bars[2].open_ms)])
        self.assertEqual(es[1].available_at_ms,bars[5].available_at_ms)

    def test_inside_and_exact_touch(self):
        bars=[bar(0,100,80),bar(1,120,90),bar(2,115,95),bar(3,114,95)]
        self.assertEqual(run(bars),[])
        self.assertEqual(run(bars+[bar(4,113,94)])[0].price_units,120)

    def test_equal_extreme_earliest(self):
        bars=[bar(0,100,80),bar(1,120,90),bar(2,120,95),bar(3,119,94)]
        self.assertEqual(run(bars)[0].origin_ms,bars[1].open_ms)

    def test_outside_extension_deferred(self):
        d=RelativePullbackStudy("15m")
        bars=[bar(0,100,80),bar(1,120,90),bar(2,140,85),bar(3,130,100),bar(4,129,99)]
        for b in bars[:3]: self.assertEqual(d.update(b),())
        self.assertTrue(d.snapshot()["deferred"])
        self.assertEqual(d.update(bars[3]),())
        e,=d.update(bars[4]); self.assertEqual(e.price_units,140)

    def test_no_forced_start_on_outside(self):
        d=RelativePullbackStudy("15m")
        for b in [bar(0,100,80),bar(1,120,70),bar(2,110,80)]: self.assertEqual(d.update(b),())
        self.assertIsNone(d.snapshot()["side"])

    def test_gap_inactive_and_incomplete(self):
        for b in (bar(2,100,80,complete=False),bar(2,100,80,trades=0),bar(3,100,80)):
            d=RelativePullbackStudy("15m")
            for x in [bar(0,100,80),bar(1,120,95),b]: self.assertEqual(d.update(x),())
            self.assertIsNone(d.snapshot()["side"])
            self.assertFalse(d.highs or d.lows)

    def test_four_hour_confirmation_boundary(self):
        bars=[bar(i,h,l,tf="4h") for i,(h,l) in enumerate([(100,80),(200,80),(140,120),(135,115)])]
        e,=run(bars); self.assertEqual(e.available_at_ms,4*WIDTHS["4h"])

    def test_order_and_options(self):
        d=RelativePullbackStudy("15m")
        d.update(bar(0,100,80))
        with self.assertRaises(ValueError): d.update(bar(0,100,80))
        with self.assertRaises(ValueError): d.update(bar(1,100,80,tf="4h"))
        with self.assertRaises(ValueError): RelativePullbackStudy("1m")
        with self.assertRaises(ValueError): RelativePullbackStudy("15m","other")

    def test_random_prefix_mirror_geometry_and_alternation(self):
        rng=random.Random(814)
        for method in METHODS:
            for _ in range(100):
                bars=[bar(i,h:=rng.randrange(120,250),rng.randrange(20,h+1)) for i in range(80)]
                es=run(bars,method)
                for a,b in zip(es,es[1:]):
                    self.assertNotEqual(a.side,b.side)
                    self.assertLess(a.origin_ms,b.origin_ms)
                    self.assertLess(a.available_at_ms,b.available_at_ms)
                    self.assertGreater(a.price_units,b.price_units) if a.side=="high" else self.assertLess(a.price_units,b.price_units)
                for e in es:
                    origin=bars[e.origin_ms//WIDTHS["15m"]]
                    self.assertEqual(e.price_units,getattr(origin,e.side+"_units"))
                    self.assertEqual(e.source_minute_ms,getattr(origin,e.side+"_source_ms"))
                for n in (1,10,40,79):
                    self.assertEqual(run(bars[:n],method),[e for e in es if e.available_at_ms<=bars[n-1].available_at_ms])
                mirror=run([bar(i,300-b.low_units,300-b.high_units,300-b.close_units) for i,b in enumerate(bars)],method)
                self.assertEqual([(e.origin_ms,e.available_at_ms,e.price_units,e.side) for e in es],
                                 [(e.origin_ms,e.available_at_ms,300-e.price_units,"low" if e.side=="high" else "high") for e in mirror])
