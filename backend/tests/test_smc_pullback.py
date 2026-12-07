import random
import unittest
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.pullback import PullbackStudy


def bar(i, hi, lo, *, tf="15m", complete=True, trades=1):
    w = WIDTHS[tf]
    c = (hi + lo) // 2
    return CompletedCandle(tf, i*w, (i+1)*w, c, hi, lo, c,
                           i*w+60000, i*w, trades, complete)


def run(bars):
    detector = PullbackStudy(bars[0].timeframe)
    return [e for b in bars for e in detector.update(b)]


class PullbackTests(unittest.TestCase):
    def test_extension_then_pullback(self):
        d = PullbackStudy("15m")
        bars = [bar(0,100,80),bar(1,120,90),bar(2,115,95),bar(3,130,100),bar(4,125,99)]
        for b in bars[:-1]:
            self.assertEqual(d.update(b), ())
        e, = d.update(bars[-1])
        self.assertEqual((e.side,e.price_units,e.origin_ms,e.source_minute_ms),
                         ("high",130,bars[3].open_ms,bars[3].high_source_ms))
        self.assertEqual((e.available_at_ms,e.pullback_price_units,e.trigger_open_ms),
                         (bars[4].available_at_ms,100,bars[4].open_ms))
        self.assertEqual(d.snapshot()["side"],"low")

    def test_real_pullback_not_merged(self):
        bars = [bar(0,100,80),bar(1,120,95),bar(2,110,90),bar(3,125,100),bar(4,118,102),bar(5,119,99)]
        events = run(bars)
        self.assertEqual([(e.side,e.price_units,e.classification) for e in events],
                         [("high",120,"H"),("low",90,"L"),("high",125,"HH")])

    def test_lower_high_does_not_replace(self):
        bars = [bar(0,100,80),bar(1,120,90),bar(2,115,99),bar(3,118,98),bar(4,110,89)]
        e, = run(bars)
        self.assertEqual(e.price_units,120)

    def test_equal_high_keeps_earliest_anchor(self):
        bars = [bar(0,100,80),bar(1,120,90),bar(2,120,98),bar(3,115,90),bar(4,115,89)]
        e, = run(bars)
        self.assertEqual(e.origin_ms,bars[1].open_ms)
        self.assertEqual(e.available_at_ms,bars[4].available_at_ms)

    def test_outside_extension_defers(self):
        d = PullbackStudy("15m")
        bars = [bar(0,100,80),bar(1,120,90),bar(2,130,85),bar(3,125,84)]
        for b in bars[:3]: self.assertEqual(d.update(b),())
        self.assertTrue(d.snapshot()["deferred"])
        e, = d.update(bars[3])
        self.assertEqual(e.price_units,130)
        self.assertFalse(d.snapshot()["deferred"])

    def test_unresolved_outside_and_inside(self):
        d = PullbackStudy("15m")
        for b in [bar(0,100,80),bar(1,110,70),bar(2,105,75)]:
            self.assertEqual(d.update(b),())
        self.assertIsNone(d.snapshot()["side"])

    def test_discontinuity_clears_state(self):
        for middle in (bar(2,100,80,complete=False),bar(2,100,80,trades=0),bar(3,100,80)):
            d = PullbackStudy("15m")
            for b in [bar(0,100,80),bar(1,120,95),middle]: self.assertEqual(d.update(b),())
            self.assertIsNone(d.snapshot()["side"])

    def test_classification_and_four_hour_clock(self):
        bars=[bar(i,h,l,tf="4h") for i,(h,l) in enumerate([(100,80),(120,95),(110,90),(125,100),(115,97),(126,105)])]
        events=run(bars)
        self.assertEqual([e.classification for e in events],["H","L","HH","HL"])
        self.assertEqual(events[-1].available_at_ms,bars[-1].available_at_ms)

    def test_prefix_mirror_and_alternation_random(self):
        rng=random.Random(42)
        for _ in range(40):
            bars=[bar(i, h:=rng.randrange(120,220),rng.randrange(20,h+1)) for i in range(60)]
            events=run(bars)
            for a,b in zip(events,events[1:]):
                self.assertNotEqual(a.side,b.side)
                self.assertLess(a.origin_ms,b.origin_ms)
                self.assertLess(a.available_at_ms,b.available_at_ms)
            for n in (1,10,30,59):
                self.assertEqual(run(bars[:n]),[e for e in events if e.available_at_ms<=bars[n-1].available_at_ms])
            mirrored=run([bar(i,300-b.low_units,300-b.high_units) for i,b in enumerate(bars)])
            self.assertEqual([(e.origin_ms,e.available_at_ms,e.price_units,e.side) for e in events],
                             [(e.origin_ms,e.available_at_ms,300-e.price_units,"low" if e.side=="high" else "high") for e in mirrored])

    def test_wrong_timeframe_and_duplicate_rejected(self):
        d=PullbackStudy("15m")
        d.update(bar(0,100,80))
        with self.assertRaises(ValueError): d.update(bar(0,100,80))
        with self.assertRaises(ValueError): d.update(bar(1,100,80,tf="4h"))
